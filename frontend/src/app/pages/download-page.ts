import { IconComponent } from '../shared/icon';
import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

interface Pack {
  version: string; installer: string;
  ides: { id: string; description: string; download: string; files: string[] }[];
  agents: { id: string; name: string; role: string; stages: string[]; depends_on: string[] }[];
}

const META: Record<string, { name: string; icon: string; start: string; blurb: string }> = {
  'claude-code': { name: 'Claude Code', icon: 'terminal', start: '/pdlc-start <your idea>', blurb: '15 sub-agents, 10 slash commands, CLAUDE.md and MCP config. True parallel agents.' },
  cursor: { name: 'Cursor', icon: 'cursor', start: '/pdlc-start', blurb: 'Rules and commands for Cursor chat. Agents run one after another.' },
  copilot: { name: 'GitHub Copilot', icon: 'branch', start: '/pdlc-start (Agent mode)', blurb: 'Custom agents, prompt files and instructions for VS Code / JetBrains.' },
  generic: { name: 'Other assistants', icon: 'wrench', start: 'Follow .pdlc/workflow.md …', blurb: 'AGENTS.md entry point for Codex, Windsurf, Kiro, Cline and others.' },
  all: { name: 'All assistants', icon: 'package', start: 'your IDE\'s /pdlc-start', blurb: 'Everything above in a single pack – ideal for mixed teams.' },
};

@Component({
  selector: 'app-download-page',
  imports: [RouterLink, IconComponent],
  template: `
    <header class="head">
      <span class="eyebrow">Get started</span>
      <h1>Install the agents</h1>
      <p class="lead">Drop the pack into <strong>your own project directory</strong> and run the full product lifecycle with the LLM already built into your IDE.
        <strong>No API key, no server-side LLM.</strong></p>
    </header>

    @if (pack(); as p) {
      <h2>1 · Choose your assistant</h2>
      <div class="grid cards">
        @for (i of p.ides; track i.id) {
          <article class="card hover tile" [class.rec]="i.id === 'claude-code'">
            @if (i.id === 'claude-code') { <span class="badge info rec-b">Recommended</span> }
            <div class="icon" aria-hidden="true"><app-icon [name]="meta(i.id).icon" [size]="24" /></div>
            <h3>{{ meta(i.id).name }}</h3>
            <p class="small muted">{{ meta(i.id).blurb }}</p>
            <p class="small"><code>{{ meta(i.id).start }}</code></p>
            <p class="small muted">{{ i.files.length }} files · v{{ p.version }}</p>
            <a class="btn primary" [href]="i.download" download>⬇ Download .zip</a>
          </article>
        }
      </div>

      <h2>2 · Install into your project</h2>
      <div class="card">
        <p>Download the installer too, then run it. It asks which assistant you use, which folder, and whether to set up the Jira / Confluence / GitHub connectors now or later.</p>
        <pre tabindex="0">curl -O {{ origin }}{{ p.installer }}
python install.py                                   # guided – asks the questions
# non-interactive / offline:
python install.py --ide claude-code --target . --zip agentic-pdlc-claude-code.zip --setup-mcp skip</pre>
        <p class="small muted">Or simply unzip the pack into the root of your project – note that unzipping does <strong>not</strong> ask about Jira / Confluence tokens; run <code>python .pdlc/tools/pdlc_setup.py mcp</code> afterwards to set them up. The installer asks only in an interactive terminal (PowerShell, Command Prompt, VS Code terminal). Need Python or Git first? See <a routerLink="/docs" fragment="prereq">Docs → Installing the prerequisites</a>.</p>
      </div>

      <h2>3 · Run it in your IDE</h2>
      <ol class="steps">
        <li>Open your project in the IDE (Claude Code, Cursor or Copilot in Agent mode).</li>
        <li>Run <code>/pdlc-start &lt;your product idea&gt;</code> – the orchestrator plans the run and executes the agents.</li>
        <li>At every gate the run stops. Read the files in <code>pdlc-docs/</code>, then <code>/pdlc-approve</code> or <code>/pdlc-reject &lt;feedback&gt;</code>.</li>
        <li>Optional: connect Jira, Confluence and GitHub – now or later with <code>python .pdlc/tools/pdlc_setup.py mcp</code>.</li>
        <li>Production deployment is never done by an agent on its own: the final gate is mandatory and you run the commands.</li>
      </ol>

      <h2>The 15 agents</h2>
      <div class="card"><table class="t"><caption class="sr">Agents</caption>
        <thead><tr><th scope="col">Agent</th><th scope="col">Role</th><th scope="col">PDLC stages</th><th scope="col">Runs after</th></tr></thead>
        <tbody>@for (a of p.agents; track a.id) {
          <tr><td><strong>{{ a.name }}</strong><br><code>{{ a.id }}</code></td><td>{{ a.role }}</td><td>{{ a.stages.join(', ') }}</td><td>{{ a.depends_on.join(', ') || '—' }}</td></tr>
        }</tbody></table></div>
    } @else { <p class="muted" role="status">Loading pack information…</p> }`,
  styles: [`.head { margin-bottom: 8px } .lead { font-size: 18px; max-width: 820px; color: var(--c-muted) } h2 { margin-top: 40px }
    .cards { grid-template-columns: repeat(auto-fill, minmax(min(250px, 100%), 1fr)) } .tile { display: flex; flex-direction: column; align-items: flex-start; position: relative; gap: 2px }
    .tile .btn { margin-top: auto } .tile p { margin-bottom: 8px } .tile.rec { border-color: var(--c-brand); box-shadow: var(--shadow-lg) } .rec-b { position: absolute; top: 16px; right: 16px }`],
})
export class DownloadPage implements OnInit {
  private http = inject(HttpClient);
  pack = signal<Pack | null>(null);
  origin = location.origin;
  ngOnInit() { this.http.get<Pack>('/api/pack').subscribe((p) => this.pack.set(p)); }
  meta = (id: string) => META[id] ?? { name: id, icon: 'package', start: '', blurb: '' };
}
