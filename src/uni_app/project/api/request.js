// uni_app/project/utils/request.js
import auth from './auth'

const BASE_URL = process.env.VUE_APP_API_URL || 'http://localhost:8000/api/v1'

function request(options) {
  const token = auth.getToken()
  const header = {
    'Content-Type': 'application/json'
  }
  if (token) {
    header['Authorization'] = `Bearer ${token}`
  }
  
  return new Promise((resolve, reject) => {
    uni.request({
      url: `${BASE_URL}${options.url}`,
      method: options.method || 'GET',
      data: options.data || options.params || {},
      header: header,
      success: (res) => {
        if (res.statusCode === 200) {
          resolve(res.data)
        } else if (res.statusCode === 401) {
          // 未授权，跳转到登录页
          auth.clearToken()
          uni.reLaunch({ url: '/pages/login/index' })
          reject(new Error('未授权'))
        } else {
          reject(new Error(res.data.message || '请求失败'))
        }
      },
      fail: (err) => {
        reject(err)
      }
    })
  })
}

// 封装 GET 和 POST 方法
request.get = (url, params = {}) => {
  return request({ url, method: 'GET', params })
}

request.post = (url, data = {}) => {
  return request({ url, method: 'POST', data })
}

request.put = (url, data = {}) => {
  return request({ url, method: 'PUT', data })
}

request.delete = (url, data = {}) => {
  return request({ url, method: 'DELETE', data })
}

export default request