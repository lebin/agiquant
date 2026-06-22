// File: src/uni_app/project/utils/auth.js
const TOKEN_KEY = 'token'
const REFRESH_TOKEN_KEY = 'refresh_token'

const auth = {
    getToken() {
        return uni.getStorageSync(TOKEN_KEY)
    },
    setToken(token) {
        uni.setStorageSync(TOKEN_KEY, token)
    },
    clearToken() {
        uni.removeStorageSync(TOKEN_KEY)
    },
    getRefreshToken() {
        return uni.getStorageSync(REFRESH_TOKEN_KEY)
    },
    setRefreshToken(refreshToken) {
        uni.setStorageSync(REFRESH_TOKEN_KEY, refreshToken)
    },
    clearRefreshToken() {
        uni.removeStorageSync(REFRESH_TOKEN_KEY)
    },
    clearAll() {
        this.clearToken()
        this.clearRefreshToken()
    },
    isLogin() {
        return !!this.getToken()
    }
}

export default auth