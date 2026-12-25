import request from './request'

// 获取公司列表
export function getCompanies(params) {
  return request.get('/companies', { params })
}

// 创建公司
export function createCompany(data) {
  return request.post('/companies', data)
}

// 更新公司
export function updateCompany(id, data) {
  return request.put(`/companies/${id}`, data)
}

// 删除公司
export function deleteCompany(id) {
  return request.delete(`/companies/${id}`)
}
