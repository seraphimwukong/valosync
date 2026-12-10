/** 车辆管理接口（示例闭环：统一经 @packages/api-client） */
import { http } from '@packages/api-client'
import type { DictItem, PageResult } from '@packages/utils'

export interface Vehicle {
  id: string
  plateNo: string
  model: string
  status: 'idle' | 'running' | 'repair'
  driver: string
  mileage: number
  companyName: string
  updatedAt: string
}

export interface VehicleQuery {
  pageNo: number
  pageSize: number
  plateNo?: string
  status?: Vehicle['status']
}

export const getVehiclePage = (params: VehicleQuery) =>
  http.get<PageResult<Vehicle>>('/vehicle/info/page', params)
export const getVehicle = (id: string) => http.get<Vehicle>('/vehicle/info/get', { id })

/** 车辆状态字典兜底（接口 /system/dict-data/list?dictType=vehicle_status 不可用时使用） */
export const VEHICLE_STATUS_DICT: DictItem[] = [
  { label: '空闲', value: 'idle', type: 'success' },
  { label: '出车', value: 'running', type: 'primary' },
  { label: '维修', value: 'repair', type: 'warning' },
]

/** 示例数据：后端未连通时 dev 环境展示 */
export const MOCK_VEHICLES: Vehicle[] = [
  {
    id: '1',
    plateNo: '京A12345',
    model: '解放 J6P',
    status: 'running',
    driver: '张三',
    mileage: 128340,
    companyName: '华北分公司',
    updatedAt: '2026-12-01 10:20:00',
  },
  {
    id: '2',
    plateNo: '沪B67890',
    model: '东风天龙',
    status: 'idle',
    driver: '李四',
    mileage: 86420,
    companyName: '华东分公司',
    updatedAt: '2026-12-03 15:02:11',
  },
  {
    id: '3',
    plateNo: '粤C24680',
    model: '重汽豪沃',
    status: 'repair',
    driver: '王五',
    mileage: 201877,
    companyName: '华南分公司',
    updatedAt: '2026-12-05 08:45:36',
  },
  {
    id: '4',
    plateNo: '川D13579',
    model: '福田欧曼',
    status: 'running',
    driver: '赵六',
    mileage: 54210,
    companyName: '西南分公司',
    updatedAt: '2026-12-07 19:30:00',
  },
]
