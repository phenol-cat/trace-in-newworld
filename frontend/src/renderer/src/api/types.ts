export type StatsRow = {
  app_name: string
  category: string
  total_seconds: number
}

export type FocusStartRequest = {
  task_name: string
  planned_duration: number
  target_apps: string[]
}

export type FocusStartResponse = {
  session_id: number
  message: string
}

export type FocusEndRequest = {
  session_id: number
  is_completed: boolean
}

export type FocusEndResponse = {
  session_id: number
  actual_duration_seconds: number
  focused_time_seconds: number
  focus_percentage: number
  message: string
  task_name : string
}



