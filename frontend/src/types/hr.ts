export type Section = 'new-employees' | 'skill-dashboard' | 'employee-list' | 'talent-pool' | 'audit-log' | 'metrics'

export interface NewEmployee {
  employee_id: string
  name: string
  email: string
  department?: string
  job_title?: string
  /** Joining date from the directory. */
  hire_date?: string | null
  /** True when they have a skill profile but still no resume. */
  has_profile?: boolean
}

export interface SkillRack {
  skill: string
  employee_count: number
}

export interface SkillHistoryEntry {
  skill: string
  skill_exp: number
  designation: string
  from: string
  to: string
}

export interface SkillEmployee {
  employee_id: string
  name: string
  email: string
  current_designation: string
  current_skill: string
  /** Years as of today. Null when there is no profile or resume to go by. */
  total_exp: number | null
  current_skill_exp: number | null
  primary_skill?: string
  secondary_skill?: string
  skill_history?: SkillHistoryEntry[]
  /** GCS blob name. Absent when the person has never uploaded a resume —
   *  which is what the download button checks before offering itself. */
  resume_path?: string
}

export const formatYears = (years?: number | null) => (years == null ? '—' : `${years} yrs`)

export type MonthlyResponse = 'Updated' | 'Declined' | 'No Response' | 'Pending'

export interface SkillSummaryRow {
  employee_id: string
  name: string
  email: string
  current_designation: string
  current_skill: string
  total_exp: number | null
  current_skill_exp: number | null
  resume_path?: string
  monthly_response?: MonthlyResponse
}

export const MONTHLY_RESPONSE_BADGE: Record<MonthlyResponse, string> = {
  'Updated':     'border-emerald-200 bg-emerald-50 text-emerald-700',
  'Declined':    'border-amber-200 bg-amber-50 text-amber-700',
  'No Response': 'border-rose-200 bg-rose-50 text-rose-700',
  'Pending':     'border-slate-200 bg-slate-50 text-slate-500',
}

export interface AuditEvent {
  _id: string
  event_type: string
  actor: string
  employee_id: string | null
  timestamp: string
  payload: Record<string, unknown>
}

export interface HRMetrics {
  overview: {
    total_employees: number
    total_with_resume: number
    pending_resumes: number
    coverage_pct: number
    bench_count: number
  }
  activity: {
    uploads_last_7d: number
    updates_last_7d: number
    invites_last_7d: number
    uploads_last_30d: number
  }
  skill_distribution: { skill: string; count: number }[]
  recent_feed: { event_type: string; actor: string; employee_id: string | null; timestamp: string }[]
}

export const AUDIT_EVENT_TYPES = [
  'RESUME_UPLOAD',
  'PROFILE_UPDATED',
  'SKILL_PROFILE_UPDATED',
  'RESUME_REGENERATED',
  'MONTHLY_UPDATE_SUBMITTED',
  'NEW_EMPLOYEE_PROVISIONED',
  'INVITE_SENT',
  'INTERN_CONVERTED',
  'EMPLOYEE_ID_REISSUED',
  'EMPLOYEE_DELETED',
]

export const AUDIT_EVENT_LABELS: Record<string, string> = {
  RESUME_UPLOAD: 'Resume Upload',
  PROFILE_UPDATED: 'Profile Updated',
  SKILL_PROFILE_UPDATED: 'Skill Profile Updated',
  RESUME_REGENERATED: 'Resume Regenerated',
  MONTHLY_UPDATE_SUBMITTED: 'Monthly Update Submitted',
  NEW_EMPLOYEE_PROVISIONED: 'New Employee Provisioned',
  INVITE_SENT: 'Invite Sent',
  INTERN_CONVERTED: 'Intern Converted',
  EMPLOYEE_ID_REISSUED: 'Employee ID Reissued',
  EMPLOYEE_DELETED: 'Employee Deleted',
  // Legacy labels — kept so historical events (pre-cleanup) still render nicely
  LOGIN: 'Login',
  LOGOUT: 'Logout',
  EXCEL_REPORT_GENERATED: 'Excel Report Generated',
}

export const AUDIT_EVENT_COLORS: Record<string, string> = {
  RESUME_UPLOAD: 'bg-indigo-50 text-indigo-700',
  PROFILE_UPDATED: 'bg-violet-50 text-violet-700',
  SKILL_PROFILE_UPDATED: 'bg-violet-50 text-violet-700',
  RESUME_REGENERATED: 'bg-teal-50 text-teal-700',
  MONTHLY_UPDATE_SUBMITTED: 'bg-amber-50 text-amber-700',
  EMPLOYEE_DELETED: 'bg-red-50 text-red-700',
  NEW_EMPLOYEE_PROVISIONED: 'bg-emerald-50 text-emerald-700',
  INVITE_SENT: 'bg-sky-50 text-sky-700',
  INTERN_CONVERTED: 'bg-emerald-50 text-emerald-700',
  EMPLOYEE_ID_REISSUED: 'bg-amber-50 text-amber-700',
  // Legacy colors — for historical events still in the DB
  LOGIN: 'bg-slate-100 text-slate-700',
  LOGOUT: 'bg-slate-100 text-slate-700',
  EXCEL_REPORT_GENERATED: 'bg-emerald-50 text-emerald-700',
}

export const SKILL_BADGE: Record<string, string> = {
  'React': 'bg-cyan-50 text-cyan-700 border border-cyan-200',
  'Angular': 'bg-red-50 text-red-700 border border-red-200',
  '.NET': 'bg-purple-50 text-purple-700 border border-purple-200',
  '.NET Full Stack': 'bg-indigo-50 text-indigo-700 border border-indigo-200',
  'Java': 'bg-orange-50 text-orange-700 border border-orange-200',
  'Java Full Stack': 'bg-amber-50 text-amber-700 border border-amber-200',
  'DevOps': 'bg-slate-100 text-slate-700 border border-slate-200',
  'AI': 'bg-violet-50 text-violet-700 border border-violet-200',
  'Automation Testing': 'bg-emerald-50 text-emerald-700 border border-emerald-200',
  'PHP & Laravel': 'bg-rose-50 text-rose-700 border border-rose-200',
  'Data Engineering': 'bg-teal-50 text-teal-700 border border-teal-200',
  'Data Analysis': 'bg-blue-50 text-blue-700 border border-blue-200',
  'UI/UX': 'bg-pink-50 text-pink-700 border border-pink-200',
  'Technical Writing': 'bg-gray-100 text-gray-700 border border-gray-200',
  'BA': 'bg-yellow-50 text-yellow-700 border border-yellow-200',
  'PO': 'bg-lime-50 text-lime-700 border border-lime-200',
  'IT': 'bg-stone-50 text-stone-700 border border-stone-200',
  'Other': 'bg-gray-100 text-gray-600 border border-gray-200',
}

export function getSkillBadgeClass(skill?: string) {
  if (!skill) return 'bg-gray-100 text-gray-400 border border-gray-200'
  return SKILL_BADGE[skill] ?? 'bg-violet-50 text-violet-700 border border-violet-200'
}
