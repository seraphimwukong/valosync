/** 日期工具（零依赖） */

const pad = (n: number, len = 2) => String(n).padStart(len, '0')

/**
 * 格式化日期
 * @example formatDate(new Date(), 'YYYY-MM-DD HH:mm:ss')
 */
export function formatDate(
  input: Date | string | number | null | undefined,
  fmt = 'YYYY-MM-DD HH:mm:ss'
): string {
  if (input === null || input === undefined || input === '') return ''
  const d = input instanceof Date ? input : new Date(input)
  if (Number.isNaN(d.getTime())) return ''
  const map: Record<string, string> = {
    YYYY: String(d.getFullYear()),
    MM: pad(d.getMonth() + 1),
    DD: pad(d.getDate()),
    HH: pad(d.getHours()),
    mm: pad(d.getMinutes()),
    ss: pad(d.getSeconds()),
    SSS: pad(d.getMilliseconds(), 3),
  }
  return fmt.replace(/YYYY|MM|DD|HH|mm|ss|SSS/g, (t) => map[t] ?? t)
}

/** 当前 Unix 秒级时间戳 */
export function unixSeconds(date: Date = new Date()): number {
  return Math.floor(date.getTime() / 1000)
}
