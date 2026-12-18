/**
 * Calculated query cost, modelled on Shopify's GraphQL rate limiting:
 *  - scalars and enums cost 0
 *  - each object costs 1
 *  - connections cost (first ?? default) × child cost, +2 for the connection
 *  - mutations cost 10
 * plus a leaky-bucket throttle (max 1000 points, restoring 50 points/second).
 */
import {
  type DocumentNode,
  type GraphQLSchema,
  type SelectionSetNode,
  type GraphQLField,
  getNamedType,
  isObjectType,
  isListType,
  getNullableType,
  Kind,
  type FragmentDefinitionNode,
} from "graphql";

export const MUTATION_COST = 10;

function argValue(node: { arguments?: readonly any[] }, name: string, vars: Record<string, unknown>): number | undefined {
  const arg = node.arguments?.find((a) => a.name.value === name);
  if (!arg) return undefined;
  if (arg.value.kind === Kind.INT) return Number(arg.value.value);
  if (arg.value.kind === Kind.VARIABLE) return Number(vars[arg.value.name.value]);
  return undefined;
}

export function calculateCost(schema: GraphQLSchema, doc: DocumentNode, variables: Record<string, unknown> = {}): number {
  const fragments = new Map<string, FragmentDefinitionNode>();
  for (const d of doc.definitions) if (d.kind === Kind.FRAGMENT_DEFINITION) fragments.set(d.name.value, d);

  const walk = (set: SelectionSetNode | undefined, parentName: string): number => {
    if (!set) return 0;
    const parent = schema.getType(parentName);
    if (!parent || !isObjectType(parent)) return 0;
    let total = 0;
    for (const sel of set.selections) {
      if (sel.kind === Kind.INLINE_FRAGMENT) {
        total += walk(sel.selectionSet, sel.typeCondition?.name.value ?? parentName);
        continue;
      }
      if (sel.kind === Kind.FRAGMENT_SPREAD) {
        const f = fragments.get(sel.name.value);
        if (f) total += walk(f.selectionSet, f.typeCondition.name.value);
        continue;
      }
      const field: GraphQLField<unknown, unknown> | undefined = parent.getFields()[sel.name.value];
      if (!field) continue;
      const named = getNamedType(field.type);
      if (!isObjectType(named)) continue; // scalar / enum: free
      const childCost = walk(sel.selectionSet, named.name);
      const isConnection = named.name.endsWith("Connection");
      if (isConnection) {
        const declaredDefault = field.args.find((a) => a.name === "first")?.defaultValue as number | undefined;
        const first = argValue(sel, "first", variables) ?? declaredDefault ?? 10;
        total += 2 + first * Math.max(childCost - 0, 0);
      } else if (isListType(getNullableType(field.type))) {
        total += 1 + childCost; // plain list of objects
      } else {
        total += 1 + childCost;
      }
    }
    return total;
  };

  let cost = 0;
  for (const d of doc.definitions) {
    if (d.kind !== Kind.OPERATION_DEFINITION) continue;
    if (d.operation === "mutation") cost += MUTATION_COST;
    else cost += walk(d.selectionSet, schema.getQueryType()!.name);
  }
  return cost;
}

/** Leaky bucket per API client. */
export class LeakyBucket {
  private available: number;
  private last: number;
  constructor(
    readonly max = 1000,
    readonly restorePerSecond = 50,
    private readonly now: () => number = () => Date.now(),
  ) {
    this.available = max;
    this.last = now();
  }
  private refill() {
    const t = this.now();
    this.available = Math.min(this.max, this.available + ((t - this.last) / 1000) * this.restorePerSecond);
    this.last = t;
  }
  /** Returns the throttle status Shopify puts in `extensions.cost`. */
  take(requested: number) {
    this.refill();
    const allowed = requested <= this.available;
    if (allowed) this.available -= requested;
    return {
      allowed,
      requestedQueryCost: requested,
      throttleStatus: { maximumAvailable: this.max, currentlyAvailable: Math.floor(this.available), restoreRate: this.restorePerSecond },
    };
  }
}
