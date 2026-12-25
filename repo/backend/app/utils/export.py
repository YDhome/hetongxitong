"""
Excel导出工具模块
"""
import io
import math
import re
import unicodedata
from datetime import datetime
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink

STATUS_MAP = {
    'active': '生效中',
    'expired': '已到期',
    'terminated': '已终止',
    'archived': '已归档',
    'pending': '待审核'
}
# 列顺序与「导出全部」保持一致，末尾附加选中导出独有的原件、备注与创建时间。
SELECTED_HEADERS = ('序号', '合同编号', '档案编号', '合同名称', '合同分类', '合作方', '所属公司', '采购方式',
                    '经办部门', '经办人', '招标日期', '中标日期', '签约金额（元）', '签约日期', '到期日期',
                    '所属年份', '状态', '内容描述', '备注', '原件文件名', '创建时间')
SELECTED_WIDTHS = (8, 15, 14, 30, 12, 20, 16, 14, 12, 10, 11, 11, 12, 12, 12, 10, 10, 40, 40, 52, 20)
FILENAME_COLUMN = SELECTED_HEADERS.index('原件文件名') + 1
# 「合同原件」工作表里放原件图标（或打开链接）的列，即 E 列“打开原件”。
ORIGINAL_SHEET_ICON_COLUMN = 5
INVALID_XML_TEXT = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')


def _optional_date(value, label, contract_id):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except (TypeError, ValueError) as exc:
        raise ValueError(f'合同 ID {contract_id} 的{label}无效，请核对后导出') from exc


def selected_excel_row(contract, originals):
    filenames = '\n'.join(item['filename'] for group in originals.values() for item in group)

    def text(key):
        value = contract[key]
        return '' if value is None else str(value)

    texts = {
        '合同编号': text('contract_no'), '档案编号': text('archive_no'), '合同名称': text('name'),
        '合同分类': text('category_name'), '合作方': text('partner_name'), '所属公司': text('company_name'),
        '采购方式': text('procurement_method'), '经办部门': text('dept'), '经办人': text('handler'),
        '内容描述': text('content_desc'), '备注': text('description'), '所属年份': text('belong_year'),
        '原件文件名': filenames, '创建时间': text('created_at')
    }
    for label, value in texts.items():
        if value and (INVALID_XML_TEXT.search(value) or len(value.encode('utf-16-le')) > 2 * 32767):
            raise ValueError(f'合同 ID {contract["id"]} 的「{label}」含 Excel 无法保存的字符或超过单元格 32767 字符上限')
    amount = contract['amount']
    if amount == '':
        amount = None
    if amount is not None and (not isinstance(amount, (float, int)) or not math.isfinite(amount)):
        raise ValueError(f'合同 ID {contract["id"]} 的签约金额无效，请核对后导出')
    return (texts['合同编号'], texts['档案编号'], texts['合同名称'], texts['合同分类'],
            texts['合作方'], texts['所属公司'], texts['采购方式'], texts['经办部门'], texts['经办人'],
            _optional_date(contract['tender_date'], '招标日期', contract['id']),
            _optional_date(contract['award_date'], '中标日期', contract['id']),
            amount,
            _optional_date(contract['sign_date'], '签约日期', contract['id']),
            _optional_date(contract['expire_date'], '到期日期', contract['id']),
            texts['所属年份'], STATUS_MAP.get(contract['status'] or '', ''),
            texts['内容描述'], texts['备注'], filenames or None, texts['创建时间'])


def wrapped_line_count(text, column_width):
    """Excel column widths use digit widths, so Chinese full-width text needs more room."""
    lines = 0
    for paragraph in text.split('\n'):
        width = sum(2 if unicodedata.east_asian_width(char) in ('W', 'F') else 1
                    for char in paragraph.expandtabs(4) if not unicodedata.combining(char))
        lines += max(1, math.ceil(width / (column_width - 2)))
    return lines


def export_sheet(wb, title, headers, widths):
    ws = wb.create_sheet(title)
    ws.freeze_panes = 'A2'
    for index, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(index)].width = width
    ws.row_dimensions[1].height = 24
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill('solid', fgColor='4472C4')
    heading = []
    for label in headers:
        cell = WriteOnlyCell(ws, label)
        cell.font, cell.fill = header_font, header_fill
        heading.append(cell)
    ws.append(heading)
    return ws


def write_ledger_rows(wb, rows, *, link_originals=True):
    ws = export_sheet(wb, '选中合同', SELECTED_HEADERS, SELECTED_WIDTHS)
    wrapping = Alignment(vertical='top', wrap_text=True)
    top = Alignment(vertical='top')
    link_font = Font(color='0563A1', underline='single')
    filename_letter = get_column_letter(FILENAME_COLUMN)
    original_letter = get_column_letter(ORIGINAL_SHEET_ICON_COLUMN)
    for row_number, (values, first_original) in enumerate(rows, 2):
        cells = [WriteOnlyCell(ws, row_number - 1)]
        lines = 1
        for value, width in zip(values, SELECTED_WIDTHS[1:]):
            cell = WriteOnlyCell(ws, value)
            cell.alignment = top
            if isinstance(value, str):
                # Excel must display the source text, including strings beginning with '=' or '#'.
                cell.data_type = 's'
                cell.alignment = wrapping
                lines = max(lines, wrapped_line_count(value, width))
            cells.append(cell)
        if link_originals and first_original is not None:
            # 跳到「合同原件」表的图标/打开列，便于直接双击或点击打开
            cells[FILENAME_COLUMN - 1].hyperlink = Hyperlink(
                ref=f'{filename_letter}{row_number}', location=f"'合同原件'!{original_letter}{first_original}",
                tooltip='查看此合同的原件')
            cells[FILENAME_COLUMN - 1].font = link_font
        cells[12].number_format = '#,##0.00'
        for index in (10, 11, 13, 14):
            cells[index].number_format = 'yyyy-mm-dd'
        if lines > 1:
            ws.row_dimensions[row_number].height = min(409, 18 * lines)
        ws.append(cells)


def export_selected_to_excel(rows, destination=None):
    """仅导出台账（列与「导出全部」一致），单工作表，没有「合同原件」表可跳转。"""
    wb = Workbook(write_only=True)
    write_ledger_rows(wb, ((values, None) for values in rows), link_originals=False)
    if destination is not None:
        wb.save(destination)
    else:
        with io.BytesIO() as output:
            wb.save(output)
            return output.getvalue()


def write_selected_workbook(contracts, destination, *, archive_targets: dict[int, str] | None = None):
    """创建带原件索引的台账；相对链接使用最终 ZIP 内的实际文件名。"""
    wb = Workbook(write_only=True)
    first_row = {}
    index_row = 2
    for contract in contracts:
        if contract.originals:
            first_row[contract.id] = index_row
            index_row += len(contract.originals)
    write_ledger_rows(wb, ((contract.values, first_row.get(contract.id)) for contract in contracts))
    sheet = export_sheet(wb, '合同原件', ('合同名称', '原件类别', '原件文件名', '说明', '打开原件', '合同编号'),
                         (36, 16, 56, 31, 20, 24))
    labels = {'electronic': '电子档', 'scan': '扫描件', 'legacy': '历史附件'}
    alignment = Alignment(vertical='center', wrap_text=True)
    link_font = Font(color='0563A1', underline='single')
    index_row = 2
    for contract in contracts:
        for original in contract.originals:
            target = archive_targets.get(index_row) if archive_targets is not None else None
            if archive_targets is None:
                note = ('双击右侧图标打开' if original.suffix in ('.doc', '.docx', '.pdf')
                        else '历史格式，仅列文件名')
            else:
                note = '点击右侧链接打开' if target else '原始内容已存入附件目录（.bin）'
            contract_name = contract.values[2] or contract.number
            values = (contract_name, labels[original.kind], original.filename, note,
                      '打开原件' if target else None, contract.number)
            cells = []
            for value in values:
                cell = WriteOnlyCell(sheet, value)
                if value is not None:
                    cell.data_type = 's'
                cell.alignment = alignment
                cells.append(cell)
            if target:
                cells[4].hyperlink = target
                cells[4].font = link_font
                cells[2].hyperlink = target
                cells[2].font = link_font
            elif archive_targets is None:
                # 嵌入原件模式：点文件名先跳到右侧图标单元格，再双击图标打开
                cells[2].hyperlink = Hyperlink(ref=f'C{index_row}',
                                               location=f"'合同原件'!E{index_row}",
                                               tooltip='双击右侧图标打开原件')
                cells[2].font = link_font
            lines = max(wrapped_line_count(contract_name, 36), wrapped_line_count(original.filename, 56))
            sheet.row_dimensions[index_row].height = min(409, max(42, 18 * lines))
            sheet.append(cells)
            index_row += 1
    wb.save(destination)

def export_contracts_to_excel(contracts: list) -> bytes:
    """导出合同列表到Excel"""
    wb = Workbook()
    ws = wb.active
    ws.title = '合同列表'
    
    # 设置表头样式
    header_font = Font(bold=True, size=12)
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_font_white = Font(bold=True, size=12, color='FFFFFF')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # 表头
    headers = ['序号', '合同编号', '档案编号', '合同名称', '合同分类', '合作方', '所属公司', '采购方式', '经办部门', '经办人', '招标日期', '中标日期', '签约金额', '签约日期', '到期日期', '所属年份', '状态', '内容描述', '创建时间']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font_white
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border
    
    # 数据行
    status_map = {
        'active': '生效中',
        'expired': '已到期',
        'terminated': '已终止',
        'archived': '已归档',
        'pending': '待审核'
    }
    
    for row, contract in enumerate(contracts, 2):
        ws.cell(row=row, column=1, value=row-1).border = thin_border
        ws.cell(row=row, column=2, value=contract.get('contract_no', '')).border = thin_border
        ws.cell(row=row, column=3, value=contract.get('archive_no', '')).border = thin_border
        ws.cell(row=row, column=4, value=contract.get('name', '')).border = thin_border
        ws.cell(row=row, column=5, value=contract.get('category_name', '')).border = thin_border
        ws.cell(row=row, column=6, value=contract.get('partner_name', '')).border = thin_border
        ws.cell(row=row, column=7, value=contract.get('company_name', '')).border = thin_border
        ws.cell(row=row, column=8, value=contract.get('procurement_method', '')).border = thin_border
        ws.cell(row=row, column=9, value=contract.get('dept', '')).border = thin_border
        ws.cell(row=row, column=10, value=contract.get('handler', '')).border = thin_border
        ws.cell(row=row, column=11, value=contract.get('tender_date', '')).border = thin_border
        ws.cell(row=row, column=12, value=contract.get('award_date', '')).border = thin_border
        ws.cell(row=row, column=13, value=contract.get('amount', 0)).border = thin_border
        ws.cell(row=row, column=14, value=contract.get('sign_date', '')).border = thin_border
        ws.cell(row=row, column=15, value=contract.get('expire_date', '')).border = thin_border
        ws.cell(row=row, column=16, value=contract.get('belong_year', '')).border = thin_border
        ws.cell(row=row, column=17, value=status_map.get(contract.get('status', ''), '')).border = thin_border
        desc_cell = ws.cell(row=row, column=18, value=contract.get('content_desc', ''))
        desc_cell.border = thin_border
        desc_cell.alignment = Alignment(vertical='top', wrap_text=True)
        ws.cell(row=row, column=19, value=contract.get('created_at', '')).border = thin_border

    # 调整列宽
    column_widths = [8, 15, 14, 30, 12, 20, 16, 14, 12, 10, 11, 11, 12, 12, 12, 10, 10, 40, 20]
    for col, width in enumerate(column_widths, 1):
        ws.column_dimensions[chr(64 + col)].width = width
    
    # 保存到字节流
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()

def export_statistics_to_excel(data: dict, title: str) -> bytes:
    """导出统计数据到Excel"""
    wb = Workbook()
    ws = wb.active
    ws.title = title
    
    # 设置样式
    header_font = Font(bold=True, size=12)
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_font_white = Font(bold=True, size=12, color='FFFFFF')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # 根据数据类型生成不同的表格
    if 'by_category' in data:
        headers = ['合同分类', '合同数量', '总金额']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font_white
            cell.fill = header_fill
            cell.border = thin_border
        
        for row, item in enumerate(data['by_category'], 2):
            ws.cell(row=row, column=1, value=item.get('name', '')).border = thin_border
            ws.cell(row=row, column=2, value=item.get('count', 0)).border = thin_border
            ws.cell(row=row, column=3, value=item.get('total_amount', 0)).border = thin_border
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()
