// File: src/web/src/store/modules/account.ts
/**
 * 账户状态管理
 * 功能：账户列表、当前账户
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface Account {
  id: string
  name: string
  account_type: 'sim' | 'real'
  broker: string
  account_number: string
  status: 'active' | 'inactive' | 'error'
  balance: number
  available: number
  frozen: number
  margin_used: number
  last_connection: string | null
  created_at: string
  updated_at: string
}

export const useAccountStore = defineStore('account', () => {
  // 状态
  const accounts = ref<Account[]>([])
  const currentAccountId = ref<string | null>(null)
  const loading = ref(false)

  // 计算属性
  const currentAccount = computed(() => {
    return accounts.value.find(a => a.id === currentAccountId.value) || null
  })

  const totalBalance = computed(() => {
    return accounts.value.reduce((sum, a) => sum + a.balance, 0)
  })

  const totalAvailable = computed(() => {
    return accounts.value.reduce((sum, a) => sum + a.available, 0)
  })

  // 方法
  function setAccounts(list: Account[]) {
    accounts.value = list
    if (!currentAccountId.value && list.length > 0) {
      currentAccountId.value = list[0].id
    }
  }

  function addAccount(account: Account) {
    accounts.value.push(account)
  }

  function updateAccount(id: string, data: Partial<Account>) {
    const idx = accounts.value.findIndex(a => a.id === id)
    if (idx !== -1) {
      accounts.value[idx] = { ...accounts.value[idx], ...data }
    }
  }

  function removeAccount(id: string) {
    accounts.value = accounts.value.filter(a => a.id !== id)
    if (currentAccountId.value === id) {
      currentAccountId.value = accounts.value.length > 0 ? accounts.value[0].id : null
    }
  }

  function switchAccount(id: string) {
    if (accounts.value.some(a => a.id === id)) {
      currentAccountId.value = id
    }
  }

  function clear() {
    accounts.value = []
    currentAccountId.value = null
  }

  return {
    accounts,
    currentAccountId,
    currentAccount,
    totalBalance,
    totalAvailable,
    loading,
    setAccounts,
    addAccount,
    updateAccount,
    removeAccount,
    switchAccount,
    clear
  }
})