// uni_app/project/pages/index/index.js
// 首页 - 仪表盘 JavaScript 逻辑
import api from '@/api'
import dayjs from 'dayjs'

export default {
  data() {
    return {
      username: '用户',
      totalEquity: 0,
      unrealizedPnl: 0,
      positionsCount: 0,
      equityChange: 0,
      equityEc: {
        lazyLoad: true
      }
    }
  },
  computed: {
    currentDate() {
      return dayjs().format('YYYY年MM月DD日')
    }
  },
  onLoad() {
    this.loadData()
  },
  onPullDownRefresh() {
    this.loadData()
  },
  methods: {
    formatMoney(val) {
      if (val === undefined || val === null) return '¥0'
      return `¥${val.toFixed(2)}`
    },
    async loadData() {
      try {
        const summary = await api.getPortfolioSummary()
        this.totalEquity = summary.total_equity
        this.unrealizedPnl = summary.unrealized_pnl
        this.positionsCount = summary.positions_count
        this.equityChange = summary.total_return
        
        const equityData = await api.getEquityCurve(30)
        this.initChart(equityData)
      } catch (error) {
        console.error('加载数据失败:', error)
        uni.showToast({ title: '加载失败', icon: 'none' })
      } finally {
        uni.stopPullDownRefresh()
      }
    },
    initChart(data) {
      if (!data || !data.dates || data.dates.length === 0) return
      
      const chart = this.$refs['equity-chart']
      // ECharts 初始化逻辑在 Vue 组件中
    }
  }
}