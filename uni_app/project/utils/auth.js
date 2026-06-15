// uni_app/project/utils/auth.js
const TOKEN_KEY = 'token'

const auth = {
  getToken() {
    return uni.getStorageSync(TOKEN_KEY)
  },
  setToken(token) {
    uni.setStorageSync(TOKEN_KEY, token)
  },
  clearToken() {
    uni.removeStorageSync(TOKEN_KEY)
  }
}

export default auth