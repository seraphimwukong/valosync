/** 示例数据源（数据源绑定占位：联调后由后端数据集接口替换） */
export const DEMO_DATA_SOURCES: Record<string, Record<string, unknown>[]> = {
  vehicleMonthly: [
    { month: '1月', mileage: 1200, fuel: 310 },
    { month: '2月', mileage: 980, fuel: 260 },
    { month: '3月', mileage: 1460, fuel: 382 },
    { month: '4月', mileage: 1320, fuel: 341 },
    { month: '5月', mileage: 1580, fuel: 405 },
    { month: '6月', mileage: 1710, fuel: 436 },
  ],
  maintenanceByType: [
    { type: '保养', count: 42 },
    { type: '维修', count: 27 },
    { type: '事故', count: 6 },
    { type: '年检', count: 18 },
  ],
}

export const DATA_SOURCE_OPTIONS = Object.keys(DEMO_DATA_SOURCES).map((k) => ({
  label: k,
  value: k,
}))
