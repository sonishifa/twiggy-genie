import { api, ApiError } from "./api";
import type { components } from "./api-types";

export type GroupTable = components["schemas"]["GroupTable"];
export type GroupSummary = components["schemas"]["GroupSummary"];
export type Menu = components["schemas"]["Menu"];

export type GroupVisit =
  | { kind: "visitor"; group: GroupSummary }
  | { kind: "member"; group: GroupTable };

/** The shared table for someone who has joined, or a summary for someone who has not. */
export async function visitGroup(code: string): Promise<GroupVisit> {
  try {
    return {
      kind: "member",
      group: await api<GroupTable>(`groups/${code}/table`),
    };
  } catch (problem) {
    const hasNotJoined =
      problem instanceof ApiError &&
      ["UNAUTHENTICATED", "NOT_A_MEMBER"].includes(problem.code);
    if (!hasNotJoined) throw problem;
    return {
      kind: "visitor",
      group: await api<GroupSummary>(`groups/${code}`),
    };
  }
}
