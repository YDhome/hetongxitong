import request from './request'

// 获取采购方式列表
export function getProcurementMethods(params) {
  return request.get('/procurement-methods', { params })
}

// 创建采购方式
export function createProcurementMethod(data) {
  return request.post('/procurement-methods', data)
}

// 更新采购方式
export function updateProcurementMethod(id, data) {
  return request.put(`/procurement-methods/${id}`, data)
}

// 删除采购方式
export function deleteProcurementMethod(id) {
  return request.delete(`/procurement-methods/${id}`)
}
