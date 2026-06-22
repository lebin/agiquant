// File: src/uni_app/project/utils/format.js
import dayjs from 'dayjs'

export function formatMoney(val) {
    if (val === undefined || val === null) return '¥0'
    return `¥${val.toFixed(2)}`
}

export function formatDate(val, format = 'YYYY-MM-DD') {
    if (!val) return '-'
    return dayjs(val).format(format)
}

export function formatTime(val) {
    if (!val) return '-'
    return dayjs(val).format('HH:mm:ss')
}

export function formatPercent(val) {
    if (val === undefined || val === null) return '0%'
    return `${val.toFixed(2)}%`
}

export function formatNumber(val) {
    if (val === undefined || val === null) return '0'
    return val.toLocaleString()
}