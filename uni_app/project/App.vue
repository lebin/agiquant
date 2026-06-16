<script>
// SPDX-FileCopyrightText: 2026 Lie Bin Zheng <lebin_zheng@foxmail.com>
// SPDX-License-Identifier: AGPL-3.0-or-later
// File: uni_app/project/App.vue

import auth from './utils/auth'
import store from './store'

export default {
  onLaunch: function() {
    console.log('App Launch')
    // 检查登录状态
    const token = auth.getToken()
    if (token) {
      store.dispatch('user/checkLogin')
    }
  },
  onShow: function() {
    console.log('App Show')
  },
  onHide: function() {
    console.log('App Hide')
  }
}
</script>

<style>
/* 全局样式 */
page {
  background-color: #f5f7fa;
  font-family: -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Helvetica, Segoe UI, Arial, Roboto, 'PingFang SC', 'miui', 'Hiragino Sans GB', 'Microsoft Yahei', sans-serif;
}
</style>