/** 常用校验 */

export const isEmpty = (v: unknown): boolean =>
  v === null || v === undefined || v === '' || (Array.isArray(v) && v.length === 0)

export const isPhone = (v: string): boolean => /^1[3-9]\d{9}$/.test(v)

export const isEmail = (v: string): boolean => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)

/** 18 位身份证（含校验位） */
export function isIdCard(v: string): boolean {
  if (!/^\d{17}[\dXx]$/.test(v)) return false
  const w = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
  const codes = '10X98765432'
  const sum = w.reduce((s, wi, i) => s + wi * Number(v[i]), 0)
  return codes[sum % 11] === v[17]!.toUpperCase()
}

/** 车牌号（含新能源） */
export const isPlateNo = (v: string): boolean =>
  /^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领][A-HJ-NP-Z][A-HJ-NP-Z0-9]{4,5}[A-HJ-NP-Z0-9挂学警港澳]$/.test(
    v
  )
