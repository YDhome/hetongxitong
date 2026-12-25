"""
采购方式路由模块（合同表单下拉的数据来源）
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime
from ..models.schemas import ProcurementMethodCreate, ProcurementMethodUpdate
from ..database import get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation

router = APIRouter(prefix='/api/procurement-methods', tags=['采购方式'])


@router.get('')
async def get_procurement_methods(
    status: Optional[int] = None,
    user: dict = Depends(get_current_user)
):
    """获取采购方式列表"""
    conn = get_db_connection()
    cursor = conn.cursor()

    if status is not None:
        cursor.execute('SELECT * FROM procurement_methods WHERE status = ? ORDER BY sort_order, id', (status,))
    else:
        cursor.execute('SELECT * FROM procurement_methods ORDER BY sort_order, id')

    methods = dict_list_from_rows(cursor.fetchall())
    conn.close()

    return {'code': 200, 'data': methods}


@router.get('/{method_id}')
async def get_procurement_method(method_id: int, user: dict = Depends(get_current_user)):
    """获取单个采购方式"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM procurement_methods WHERE id = ?', (method_id,))
    method = dict_from_row(cursor.fetchone())
    conn.close()

    if not method:
        raise HTTPException(status_code=404, detail='采购方式不存在')

    return {'code': 200, 'data': method}


@router.post('')
async def create_procurement_method(
    method: ProcurementMethodCreate,
    user: dict = Depends(require_permission('category:manage'))
):
    """创建采购方式"""
    name = (method.name or '').strip()
    if not name:
        raise HTTPException(status_code=400, detail='请填写采购方式名称')
    conn = get_db_connection()
    cursor = conn.cursor()

    if cursor.execute('SELECT id FROM procurement_methods WHERE name = ?', (name,)).fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail='该采购方式已存在')

    code = (method.code or '').strip() or None
    try:
        cursor.execute('''
            INSERT INTO procurement_methods (name, code, description, sort_order, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 1, ?, ?)
        ''', (name, code, method.description, method.sort_order,
              datetime.now().isoformat(), datetime.now().isoformat()))
        method_id = cursor.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f'创建失败: {str(e)}')

    log_operation(user['id'], user['username'], '采购方式', '新增', f'新增采购方式: {name}')

    conn.close()
    return {'code': 200, 'message': '创建成功', 'data': {'id': method_id}}


@router.put('/{method_id}')
async def update_procurement_method(
    method_id: int,
    method: ProcurementMethodUpdate,
    user: dict = Depends(require_permission('category:manage'))
):
    """更新采购方式；改名时同步已引用该名称的合同。"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM procurement_methods WHERE id = ?', (method_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='采购方式不存在')

    update_fields = []
    update_values = []
    new_name = None

    if method.name is not None:
        new_name = (method.name or '').strip()
        if not new_name:
            conn.close()
            raise HTTPException(status_code=400, detail='请填写采购方式名称')
        if new_name != existing['name'] and cursor.execute(
                'SELECT id FROM procurement_methods WHERE name = ? AND id != ?', (new_name, method_id)).fetchone():
            conn.close()
            raise HTTPException(status_code=400, detail='该采购方式已存在')
        update_fields.append('name = ?')
        update_values.append(new_name)
    if method.code is not None:
        update_fields.append('code = ?')
        update_values.append((method.code or '').strip() or None)
    if method.description is not None:
        update_fields.append('description = ?')
        update_values.append(method.description)
    if method.sort_order is not None:
        update_fields.append('sort_order = ?')
        update_values.append(method.sort_order)
    if method.status is not None:
        update_fields.append('status = ?')
        update_values.append(method.status)

    if update_fields:
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().isoformat())
        update_values.append(method_id)
        cursor.execute(f'UPDATE procurement_methods SET {", ".join(update_fields)} WHERE id = ?', update_values)
        # 合同里保存的是采购方式名称，改名后同步历史合同，避免筛选与展示不一致。
        if new_name and new_name != existing['name']:
            cursor.execute('UPDATE contracts SET procurement_method = ? WHERE procurement_method = ?',
                           (new_name, existing['name']))
        conn.commit()

    conn.close()
    log_operation(user['id'], user['username'], '采购方式', '修改', f'修改采购方式: {existing["name"]}')

    return {'code': 200, 'message': '更新成功'}


@router.delete('/{method_id}')
async def delete_procurement_method(
    method_id: int,
    user: dict = Depends(require_permission('category:manage'))
):
    """删除采购方式"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM procurement_methods WHERE id = ?', (method_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='采购方式不存在')

    cursor.execute('SELECT COUNT(*) FROM contracts WHERE procurement_method = ?', (existing['name'],))
    if cursor.fetchone()[0] > 0:
        conn.close()
        raise HTTPException(status_code=400, detail='该采购方式已被合同使用，无法删除')

    cursor.execute('DELETE FROM procurement_methods WHERE id = ?', (method_id,))
    conn.commit()
    conn.close()

    log_operation(user['id'], user['username'], '采购方式', '删除', f'删除采购方式: {existing["name"]}')

    return {'code': 200, 'message': '删除成功'}
