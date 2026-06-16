// SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
// SPDX-License-Identifier: AGPL-3.0-or-later
// File: uni_app/project/store/index.js

import Vue from 'vue'
import Vuex from 'vuex'
import user from './modules/user'
import portfolio from './modules/portfolio'

Vue.use(Vuex)

const store = new Vuex.Store({
  modules: {
    user,
    portfolio
  }
})

export default store