import { execute, parse, validate, type ExecutionResult, NoSchemaIntrospectionCustomRule, specifiedRules } from "graphql";
import { schema } from "./schema.ts";
import { rootValue } from "./resolvers.ts";
import { LeakyBucket, calculateCost } from "./cost.ts";

const buckets = new Map<string, LeakyBucket>();
export const MAX_SINGLE_QUERY_COST = 1000;

export interface GqlRequest { query: string; variables?: Record<string, unknown>; clientId?: string; production?: boolean }

/** Parse → validate → cost-check → throttle → execute, returning cost in extensions. */
export async function runGraphQL(req: GqlRequest, bucketFactory = () => new LeakyBucket()): Promise<ExecutionResult> {
  let document;
  try {
    document = parse(req.query);
  } catch (e) {
    return { errors: [{ message: (e as Error).message } as any] };
  }
  // Introspection is commonly disabled in production.
  const rules = req.production ? [...specifiedRules, NoSchemaIntrospectionCustomRule] : specifiedRules;
  const errors = validate(schema, document, rules);
  if (errors.length) return { errors };

  const cost = calculateCost(schema, document, req.variables ?? {});
  if (cost > MAX_SINGLE_QUERY_COST) {
    return { errors: [{ message: `Query cost ${cost} exceeds the single-query maximum of ${MAX_SINGLE_QUERY_COST}`, extensions: { code: "MAX_COST_EXCEEDED" } } as any] };
  }
  const key = req.clientId ?? "anonymous";
  if (!buckets.has(key)) buckets.set(key, bucketFactory());
  const status = buckets.get(key)!.take(cost);
  if (!status.allowed) {
    return { errors: [{ message: "Throttled", extensions: { code: "THROTTLED" } } as any], extensions: { cost: status } };
  }
  const result = await execute({ schema, document, rootValue, variableValues: req.variables ?? {} });
  return { ...result, extensions: { cost: status } };
}

export function resetBuckets() {
  buckets.clear();
}
