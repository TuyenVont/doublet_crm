export const TASK_STATUSES = ['Backlog', 'Todo', 'In Progress', 'Done', 'Canceled']
export const TASK_PRIORITIES = ['Low', 'Medium', 'High', 'Urgent']
export const TASK_DUE_FILTERS = ['All', 'Overdue', 'Due Today', 'Upcoming']

export function localDate(date = new Date()) {
  const pad = (value) => String(value).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function localDateTime(date = new Date()) {
  const pad = (value) => String(value).padStart(2, '0')
  return `${localDate(date)} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
}

export function defaultTaskFilterState() {
  return {
    myTasks: true,
    status: '',
    priority: '',
    due: 'All',
  }
}

export function parseTaskFilterQuery(query = {}) {
  const defaults = defaultTaskFilterState()
  const rawStatus = typeof query?.status === 'string' ? query.status : ''
  const rawPriority = typeof query?.priority === 'string' ? query.priority : ''
  const rawDue = typeof query?.due_date_filter === 'string' ? query.due_date_filter : ''

  return {
    myTasks: query?.my_tasks !== '0',
    status: TASK_STATUSES.includes(rawStatus) ? rawStatus : defaults.status,
    priority: TASK_PRIORITIES.includes(rawPriority) ? rawPriority : defaults.priority,
    due: TASK_DUE_FILTERS.includes(rawDue) ? rawDue : defaults.due,
  }
}

export function isDefaultTaskFilter(state = {}) {
  const defaults = defaultTaskFilterState()
  return (
    Boolean(state.myTasks) === defaults.myTasks &&
    (state.status || '') === defaults.status &&
    (state.priority || '') === defaults.priority &&
    (state.due || 'All') === defaults.due
  )
}

export function buildTaskFilterQuery(currentQuery = {}, state = {}) {
  const next = { ...currentQuery }
  next.my_tasks = state.myTasks ? '1' : '0'
  next.due_date_filter = TASK_DUE_FILTERS.includes(state.due) ? state.due : 'All'

  if (state.status && TASK_STATUSES.includes(state.status)) {
    next.status = state.status
  } else {
    delete next.status
  }

  if (state.priority && TASK_PRIORITIES.includes(state.priority)) {
    next.priority = state.priority
  } else {
    delete next.priority
  }

  return next
}

export function buildTaskFilters({
  focusedTask = '',
  myTasks = true,
  user = '',
  status = '',
  priority = '',
  due = 'All',
  now = new Date(),
} = {}) {
  if (focusedTask) return [['name', '=', focusedTask]]

  const result = []
  if (myTasks && user) result.push(['assigned_to', '=', user])
  if (status) result.push(['status', '=', status])
  if (priority) result.push(['priority', '=', priority])

  if (due === 'Overdue') {
    result.push(['due_date', '<', localDateTime(now)])
    result.push(['status', 'not in', ['Done', 'Canceled']])
  } else if (due === 'Due Today') {
    const today = localDate(now)
    result.push(['due_date', 'between', [`${today} 00:00:00`, `${today} 23:59:59`]])
  } else if (due === 'Upcoming') {
    result.push(['due_date', '>', localDateTime(now)])
  }

  return result
}
