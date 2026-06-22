// File: src/uni_app/project/api/config.js
// API 配置

// 环境切换
const ENV = process.env.NODE_ENV || 'development'

const config = {
    development: {
        baseURL: 'http://localhost:8000/api/v1',
        timeout: 30000,
        enableLog: true
    },
    production: {
        baseURL: 'https://your-production-server.com/api/v1',
        timeout: 30000,
        enableLog: false
    }
}

export default config[ENV]