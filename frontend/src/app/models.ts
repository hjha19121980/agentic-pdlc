export interface AgentInfo {
  id: string; name: string; role: string; stages: string[]; depends_on: string[]; tools: string[]; responsibilities: string[];
  outputs: { key: string; title: string; format: string }[]; skippable: boolean;
}
export interface Catalog {
  agents: AgentInfo[]; stages: { name: string; agents: string[] }[];
  gates: { id: string; title: string; policy: string; mandatory: boolean }[];
}
