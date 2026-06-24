// File: src/web/src/composables/useIdempotent.ts
/**
 * 幂等性保障组合函数
 * 功能：生成幂等键，防止重复提交
 */
import { ref } from 'vue'

export function useIdempotent() {
  const usedKeys = ref<Set<string>>(new Set())

  // 生成幂等键
  function generateKey(params: any): string {
    const data = JSON.stringify({
      ...params,
      timestamp: Math.floor(Date.now() / 60000) // 分钟级粒度
    })
    // 简单哈希（生产环境应使用SHA256）
    let hash = 0
    for (let i = 0; i < data.length; i++) {
      const char = data.charCodeAt(i)
      hash = ((hash << 5) - hash) + char
      hash = hash & hash
    }
    return 'idem_' + Math.abs(hash).toString(36) + '_' + Date.now().toString(36).slice(-4)
  }

  // 检查是否已使用
  function isUsed(key: string): boolean {
    return usedKeys.value.has(key)
  }

  // 标记为已使用
  function markUsed(key: string) {
    usedKeys.value.add(key)
  }

  // 清理过期键（按时间清理，这里简化）
  function cleanup() {
    // 实际应清理超过5分钟的键
    if (usedKeys.value.size > 100) {
      usedKeys.value.clear()
    }
  }

  // 执行幂等操作
  async function executeWithIdempotency<T>(
    action: (key: string) => Promise<T>,
    params: any
  ): Promise<T> {
    const key = generateKey(params)
    if (isUsed(key)) {
      throw new Error('重复请求已拦截')
    }
    markUsed(key)
    try {
      const result = await action(key)
      return result
    } catch (error) {
      // 如果失败，移除键允许重试
      usedKeys.value.delete(key)
      throw error
    }
  }

  return {
    generateKey,
    isUsed,
    markUsed,
    cleanup,
    executeWithIdempotency
  }
}