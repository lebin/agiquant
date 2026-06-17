// SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
// SPDX-License-Identifier: AGPL-3.0-or-later
// File: uni_app/project/main.js

import Vue from 'vue'
import App from './App'
import store from './store'
import request from './utils/request'
import auth from './utils/auth'

// 注册全局工具
Vue.prototype.$request = request
Vue.prototype.$auth = auth
Vue.prototype.$store = store

Vue.config.productionTip = false

App.mpType = 'app'

const app = new Vue({
  store,
  ...App
})

app.$mount()

// 全局错误处理
Vue.config.errorHandler = function(err, vm, info) {
  console.error('Vue Error:', err, info)
}