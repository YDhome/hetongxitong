"""
所属公司路由模块
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime
from ..models.schemas import CompanyCreate, CompanyUpdate, BaseResponse
from ..database import get_db_connection, dict_from_row, dict_list_from_rows
from ..utils.auth import get_current_user, require_permission
from ..utils.logger import log_operation

router = APIRouter(prefix='/api/companies', tags=['所属公司'])


@router.get('')
async def get_companies(
    status: Optional[int] = None,
    user: dict = Depends(get_current_user)
):
    """获取所属公司列表"""
    conn = get_db_connection()
    cursor = conn.cursor()

    if status is not None:
        cursor.execute('SELECT * FROM companies WHERE status = ? ORDER BY sort_order', (status,))
    else:
        cursor.execute('SELECT * FROM companies ORDER BY sort_order')

    companies = dict_list_from_rows(cursor.fetchall())
    conn.close()

    return {'code': 200, 'data': companies}


@router.get('/{company_id}')
async def get_company(company_id: int, user: dict = Depends(get_current_user)):
    """获取单个所属公司"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM companies WHERE id = ?', (company_id,))
    company = dict_from_row(cursor.fetchone())
    conn.close()

    if not company:
        raise HTTPException(status_code=404, detail='公司不存在')

    return {'code': 200, 'data': company}


@router.post('')
async def create_company(
    company: CompanyCreate,
    user: dict = Depends(require_permission('category:manage'))
):
    """创建所属公司"""
    conn = get_db_connection()
    cursor = conn.cursor()

    code = (company.code or '').strip() or None
    try:
        cursor.execute('''
            INSERT INTO companies (name, code, description, sort_order, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 1, ?, ?)
        ''', (company.name, code, company.description, company.sort_order,
              datetime.now().isoformat(), datetime.now().isoformat()))
        company_id = cursor.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f'创建失败: {str(e)}')

    log_operation(user['id'], user['username'], '所属公司', '新增', f'新增公司: {company.name}')

    conn.close()
    return {'code': 200, 'message': '创建成功', 'data': {'id': company_id}}


@router.put('/{company_id}')
async def update_company(
    company_id: int,
    company: CompanyUpdate,
    user: dict = Depends(require_permission('category:manage'))
):
    """更新所属公司"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM companies WHERE id = ?', (company_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='公司不存在')

    update_fields = []
    update_values = []

    if company.name is not None:
        update_fields.append('name = ?')
        update_values.append(company.name)
    if company.code is not None:
        update_fields.append('code = ?')
        update_values.append((company.code or '').strip() or None)
    if company.description is not None:
        update_fields.append('description = ?')
        update_values.append(company.description)
    if company.sort_order is not None:
        update_fields.append('sort_order = ?')
        update_values.append(company.sort_order)
    if company.status is not None:
        update_fields.append('status = ?')
        update_values.append(company.status)

    if update_fields:
        update_fields.append('updated_at = ?')
        update_values.append(datetime.now().isoformat())
        update_values.append(company_id)

        cursor.execute(f'UPDATE companies SET {", ".join(update_fields)} WHERE id = ?', update_values)
        conn.commit()

    conn.close()
    log_operation(user['id'], user['username'], '所属公司', '修改', f'修改公司: {existing["name"]}')

    return {'code': 200, 'message': '更新成功'}


@router.delete('/{company_id}')
async def delete_company(
    company_id: int,
    user: dict = Depends(require_permission('category:manage'))
):
    """删除所属公司"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM companies WHERE id = ?', (company_id,))
    existing = dict_from_row(cursor.fetchone())
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail='公司不存在')

    # 检查是否有关联合同
    cursor.execute('SELECT COUNT(*) FROM contracts WHERE company_id = ?', (company_id,))
    count = cursor.fetchone()[0]
    if count > 0:
        conn.close()
        raise HTTPException(status_code=400, detail='该公司下存在合同，无法删除')

    cursor.execute('DELETE FROM companies WHERE id = ?', (company_id,))
    conn.commit()
    conn.close()

    log_operation(user['id'], user['username'], '所属公司', '删除', f'删除公司: {existing["name"]}')

    return {'code': 200, 'message': '删除成功'}
