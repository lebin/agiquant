// File: src/web/src/store/modules/order.ts
/**
 * 订单状态管理
 * 功能：订单列表、订单详情
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface Order {
  id: number
  order_id: string
  account_id: string
  symbol: string
  side: 'buy' | 'sell'
  type: 'limit' | 'market'
  quantity: number
  price: number | null
  filled_quantity: number
  filled_price: number
  status: 'pending' | 'partial' | 'filled' | 'cancelled' | 'rejected'
  commission: number
  created_at: string
  updated_at: string
}

export const useOrderStore = defineStore('order', () => {
  // 状态
  const orders = ref<Order[]>([])
  const currentOrder = ref<Order | null>(null)
  const loading = ref(false)
  const total = ref(0)

  // 方法
  function setOrders(list: Order[]) {
    orders.value = list
  }

  function setCurrentOrder(order: Order) {
    currentOrder.value = order
  }

  function updateOrderStatus(orderId: number, status: string) {
    const idx = orders.value.findIndex(o => o.id === orderId)
    if (idx !== -1) {
      orders.value[idx].status = status as any
    }
    if (currentOrder.value?.id === orderId) {
      currentOrder.value.status = status as any
    }
  }

  function addOrder(order: Order) {
    orders.value.unshift(order)
  }

  function setTotal(count: number) {
    total.value = count
  }

  function clear() {
    orders.value = []
    currentOrder.value = null
  }

  return {
    orders,
    currentOrder,
    loading,
    total,
    setOrders,
    setCurrentOrder,
    updateOrderStatus,
    addOrder,
    setTotal,
    clear
  }
})