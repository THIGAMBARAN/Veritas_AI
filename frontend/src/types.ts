export type Mode = 'simulation' | 'market';
export type Scenario = 'none' | 'rate_hike';
export interface Evidence {
  id: string;
  source: string;
  passage: string;
  url: string | null;
  mode: Mode;
  sha256: string;
  retrieved_at: string;
  kind: string;
  locator?: string | null;
  document_sha256?: string | null;
}
export interface Result {
  symbol: string;
  mode: Mode;
  at: string;
  baseline: number;
  probability: number;
  brier: number;
  reference_brier: number;
  validation_samples: number;
  agents: { name: string; position: string; text: string; refs: string[] }[];
  evidence: Evidence[];
  security: { status: string; reason: string };
  portfolio: {
    capital: number;
    cash: number;
    stress_loss: number;
    stress_drawdown: number;
    defensive: boolean;
    positions: { symbol: string; sector: string; amount: number; weight: number }[];
    policy: string;
  };
  disclaimer: string;
  event: string | null;
  tamil: string;
  debate: {engine:string;decision:string;summary:string;proposals:{id:string;agent:string;claim:string;score:number;refs:string[]}[];rebuttals:{agent:string;target:string;text:string;refs:string[]}[]};
  paper: {nav:number;peak:number;drawdown:number;halted:boolean;cash:number;stress_nav:number;history:{nav:number;drawdown:number}[]} | null;
}
export interface ResearchRequest {
  symbol: string;
  mode: Mode;
  text: string;
  scenario: Scenario;
  copies: number;
  rate_bps: number;
  book?: string;
}
