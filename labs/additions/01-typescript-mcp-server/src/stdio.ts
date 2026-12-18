import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { buildServer } from "./server.ts";

const server = buildServer();
await server.connect(new StdioServerTransport());
console.error("martech-demo-ts MCP server running on stdio");
