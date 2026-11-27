// KONTRAKT s backendem – zrcadlí backend/kmz/schemas.py a service.py. Měň obě strany najednou!

export type Grade = "0" | "I" | "II" | "IIIa" | "IIIb" | "IVa" | "IVb" | "V";
export const GRADES: Grade[] = ["0", "I", "II", "IIIa", "IIIb", "IVa", "IVb", "V"];

export interface Evidence {
  doc_id: string;
  evidence_id?: string | null; // MDTcore formát "SYN-0008-epi07#2"
  doc_type: string;
  when: string;
  day: number;
  quote: string;
  start: number | null;
  end: number | null;
  verified: boolean;
}

export interface Complication {
  id: string;
  label: string;
  category: string;
  day: number | null;
  grade: Grade;
  interventions: string[];
  organ_failures: string[];
  rationale: string;
  evidence: Evidence[];
  source: "catalog" | "generic" | "llm" | "manual";
  borderline: Grade[];
}

export interface Flag {
  code: string;
  message: string;
  severity: "info" | "warn" | "critical";
  evidence: Evidence[];
}

export interface Prediction {
  case_id: string;
  grade: Grade;
  confidence: number;
  needs_review: boolean;
  abstain: boolean;
  alternatives: { grade: Grade; reason: string }[];
  cci: number;
  complications: Complication[];
  flags: Flag[];
  reasoning_trace: string[];
  method: string;
}

export interface Signal {
  kind: string;
  label: string;
  weight: number;
  value: number | null;
  evidence: Evidence;
}

export interface Alert {
  id: string;
  hours: number;
  day: number;
  score: number;
  title: string;
  suspected: string;
  signals: Signal[];
  lead_hours: number | null;
  first_documented_hours: number | null;
}

export interface RiskFactor {
  key: string;
  label: string;
  value: string;
  weight: number;
  evidence: Evidence | null;
}

export interface CaseSummary {
  case_id: string;
  sex: "F" | "M" | null;
  age: number | null;
  diagnosis: string | null;
  operation: string | null;
  admission_day: number | null;
  discharge_day: number | null;
  n_documents: number;
}

export interface ReviewInfo {
  action: "confirm" | "correct" | "unclear";
  grade: Grade | null;
  reviewer: string;
  ts: string;
}

export interface CaseRow extends CaseSummary {
  grade: Grade;
  confidence: number;
  needs_review: boolean;
  abstain: boolean;
  alternatives: Grade[];
  cci: number;
  n_complications: number;
  top_complication: string | null;
  n_flags: number;
  critical_flags: number;
  n_alerts: number;
  first_alert_day: number | null;
  lead_hours: number | null;
  review: ReviewInfo | null;
  final_grade: Grade;
  method: string;
}

export interface DocumentT {
  doc_id: string;
  type: string;
  label: string;
  day: number;
  hours: number;
  when: string;
  text: string;
  meta: Record<string, string>;
}

export interface AuditRow {
  id: number;
  ts: string;
  case_id: string;
  action: string;
  grade: Grade | null;
  model_grade: Grade;
  model_version: string;
  reason: string;
  reviewer: string;
}

export interface CaseDetail {
  case: CaseSummary;
  prediction: Prediction;
  documents: DocumentT[];
  signals: {
    enabled: boolean;
    timeline: { doc_id: string; hours: number; day: number; type: string; signals: Signal[]; score: number }[];
    alerts: Alert[];
  };
  risk: { score: number; factors: RiskFactor[] };
  audit: AuditRow[];
  ladder: LadderRung[];
  grade_descriptions: Record<Grade, string>;
  replay_until_hours: number | null;
  max_hours: number;
}

export interface Stats {
  n_cases: number;
  grade_distribution: Record<Grade, number>;
  needs_review: number;
  abstain: number;
  with_alerts: number;
  median_lead_hours: number | null;
  reviewed: number;
  corrected: number;
  agreement_with_doctor: number | null;
  mean_cci: number;
}

export interface LadderRung {
  grade: Grade;
  criterion: string;
  met: boolean;
  evidence: Evidence | null;
  status: "doloženo" | "není podmínkou" | "nenalezeno";
  is_proposed: boolean;
}
