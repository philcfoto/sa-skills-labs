/**
 * Typed domain model for a synthetic retail CDP.
 * Shows the TypeScript features SAs meet in vendor SDKs: interfaces, union
 * types, discriminated unions, generics and type guards.
 */
import { randomUUID } from "node:crypto";

export type Channel = "email" | "sms" | "push";

export interface Customer {
  id: string;
  firstName: string;
  tier: "bronze" | "silver" | "gold";
  lifetimeValueGbp: number;
  daysSinceLastOrder: number;
  consent: Record<Channel, boolean>;
}

export interface Segment {
  id: string;
  name: string;
  description: string;
  rule: (c: Customer) => boolean;
}

/** Generic API envelope — the pattern most vendor SDKs expose. */
export type ApiResponse<T> =
  | { ok: true; data: T }
  | { ok: false; error: { code: "NOT_FOUND" | "FORBIDDEN" | "INVALID"; message: string } };

export const ok = <T>(data: T): ApiResponse<T> => ({ ok: true, data });
export const fail = <T = never>(
  code: "NOT_FOUND" | "FORBIDDEN" | "INVALID",
  message: string,
): ApiResponse<T> => ({ ok: false, error: { code, message } });

export const CUSTOMERS: readonly Customer[] = [
  { id: "c1", firstName: "Sofia", tier: "gold", lifetimeValueGbp: 1240, daysSinceLastOrder: 12, consent: { email: true, sms: true, push: false } },
  { id: "c2", firstName: "Grace", tier: "silver", lifetimeValueGbp: 410, daysSinceLastOrder: 95, consent: { email: true, sms: false, push: true } },
  { id: "c3", firstName: "Omar", tier: "bronze", lifetimeValueGbp: 60, daysSinceLastOrder: 200, consent: { email: false, sms: false, push: false } },
  { id: "c4", firstName: "Priya", tier: "gold", lifetimeValueGbp: 2210, daysSinceLastOrder: 140, consent: { email: true, sms: true, push: true } },
  { id: "c5", firstName: "Liam", tier: "silver", lifetimeValueGbp: 530, daysSinceLastOrder: 30, consent: { email: false, sms: true, push: false } },
  { id: "c6", firstName: "Chen", tier: "gold", lifetimeValueGbp: 980, daysSinceLastOrder: 101, consent: { email: true, sms: false, push: false } },
];

export const SEGMENTS: readonly Segment[] = [
  { id: "vip", name: "VIP customers", description: "Gold tier", rule: (c) => c.tier === "gold" },
  { id: "lapsing", name: "Lapsing customers", description: "No order in 90+ days", rule: (c) => c.daysSinceLastOrder >= 90 },
  { id: "lapsing_vip", name: "Lapsing VIPs", description: "Gold tier, no order in 90+ days", rule: (c) => c.tier === "gold" && c.daysSinceLastOrder >= 90 },
];

export function findSegment(id: string): ApiResponse<Segment> {
  const s = SEGMENTS.find((x) => x.id === id);
  return s ? ok(s) : fail("NOT_FOUND", `Unknown segment '${id}'. Use list_segments to see valid IDs.`);
}

/** Consent-aware audience size: only customers opted in for the channel count. */
export function segmentSize(id: string, channel: Channel): ApiResponse<{ total: number; reachable: number }> {
  const seg = findSegment(id);
  if (!seg.ok) return seg;
  const members = CUSTOMERS.filter(seg.data.rule);
  return ok({ total: members.length, reachable: members.filter((c) => c.consent[channel]).length });
}

export interface Draft {
  draftId: string;
  segmentId: string;
  channel: Channel;
  message: string;
  approvalToken: string;
  status: "pending_approval" | "sent";
}

const drafts = new Map<string, Draft>();

export function draftCampaign(segmentId: string, channel: Channel, message: string): ApiResponse<Draft> {
  const seg = findSegment(segmentId);
  if (!seg.ok) return seg;
  if (channel === "sms" && message.length > 160) return fail("INVALID", "SMS copy must be 160 characters or fewer.");
  const draft: Draft = { draftId: randomUUID(), segmentId, channel, message, approvalToken: randomUUID(), status: "pending_approval" };
  drafts.set(draft.draftId, draft);
  return ok(draft);
}

export function sendCampaign(draftId: string, approvalToken: string, allowWrites: boolean): ApiResponse<Draft> {
  if (!allowWrites) return fail("FORBIDDEN", "Server is read-only. Start it with ALLOW_WRITES=true to enable sending.");
  const d = drafts.get(draftId);
  if (!d) return fail("NOT_FOUND", `Unknown draft '${draftId}'.`);
  if (d.approvalToken !== approvalToken) return fail("FORBIDDEN", "Approval token does not match; a human must approve this draft.");
  d.status = "sent";
  return ok(d);
}

/** Privacy by design: never expose more than a first name and tier. */
export type PublicProfile = Pick<Customer, "id" | "firstName" | "tier">;
export const toPublic = ({ id, firstName, tier }: Customer): PublicProfile => ({ id, firstName, tier });
