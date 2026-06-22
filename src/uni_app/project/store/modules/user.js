// File: src/uni_app/project/store/modules/user.js
import auth from '@/utils/auth'

const user = {
    namespaced: true,
    state: {
        token: auth.getToken(),
        userInfo: null,
        isLogin: false
    },
    mutations: {
        SET_TOKEN(state, token) {
            state.token = token
            auth.setToken(token)
        },
        SET_USER_INFO(state, info) {
            state.userInfo = info
        },
        SET_LOGIN_STATUS(state, status) {
            state.isLogin = status
        }
    },
    actions: {
        async checkLogin({ commit, state }) {
            if (!state.token) {
                commit('SET_LOGIN_STATUS', false)
                return
            }
            try {
                // 验证 token 有效性
                commit('SET_LOGIN_STATUS', true)
            } catch (error) {
                commit('SET_LOGIN_STATUS', false)
            }
        },
        logout({ commit }) {
            auth.clearToken()
            commit('SET_TOKEN', null)
            commit('SET_USER_INFO', null)
            commit('SET_LOGIN_STATUS', false)
        }
    }
}

export default user