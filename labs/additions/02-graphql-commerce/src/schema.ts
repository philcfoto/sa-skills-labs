import { buildSchema } from "graphql";

/** A cut-down storefront schema in the style of Shopify's Storefront API. */
export const typeDefs = /* GraphQL */ `
  type Money { amount: Float!, currencyCode: String! }

  type Variant { id: ID!, title: String!, price: Money!, availableForSale: Boolean! }

  type VariantConnection { nodes: [Variant!]! }

  type Product {
    id: ID!
    handle: String!
    title: String!
    vendor: String!
    tags: [String!]!
    variants(first: Int = 10): VariantConnection!
  }

  type ProductConnection { nodes: [Product!]!, pageInfo: PageInfo! }
  type PageInfo { hasNextPage: Boolean!, endCursor: String }

  type Collection { id: ID!, handle: String!, title: String!, products(first: Int = 10, after: String): ProductConnection! }

  type CartLine { id: ID!, quantity: Int!, merchandise: Variant! }
  type Cart { id: ID!, lines: [CartLine!]!, totalQuantity: Int!, cost: Money! }

  type UserError { field: [String!], message: String! }
  type CartPayload { cart: Cart, userErrors: [UserError!]! }

  input CartLineInput { merchandiseId: ID!, quantity: Int! = 1 }

  type Query {
    product(handle: String!): Product
    products(first: Int = 10, after: String, query: String): ProductConnection!
    collection(handle: String!): Collection
    cart(id: ID!): Cart
  }

  type Mutation {
    cartCreate(lines: [CartLineInput!]): CartPayload!
    cartLinesAdd(cartId: ID!, lines: [CartLineInput!]!): CartPayload!
  }
`;

export const schema = buildSchema(typeDefs);
