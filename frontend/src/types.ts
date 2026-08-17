export type Role = "admin" | "viewer";

export interface User {
  id: number;
  email: string;
  role: Role;
  is_active: boolean;
}

export interface ComparisonSeries {
  labels: string[];
  current: number[];
  previous: number[];
  current_total: number;
  previous_total: number;
  metric: string;
  granularity: string;
  date_from: string;
  date_to: string;
  prev_date_from: string;
  prev_date_to: string;
  source: string;
}

export interface ReportSchedule {
  id: number;
  name: string;
  metric: string;
  date_rule: string;
  recipients: string[];
  cadence: string;
  day_of_month: number;
  hour: number;
  is_active: boolean;
}

export interface SmtpConfig {
  host: string;
  port: number;
  username: string;
  password_set: boolean;
  use_tls: boolean;
  use_starttls: boolean;
  from_email: string;
  from_name: string;
}

export interface PrestashopConnection {
  db_host: string;
  db_port: number;
  db_name: string;
  db_user: string;
  db_password_set: boolean;
  table_prefix: string;
  api_url: string;
  api_key_set: boolean;
  is_active: boolean;
}

export interface ConnectionTestResult {
  ok: boolean;
  path: string;
  detail: string;
}
