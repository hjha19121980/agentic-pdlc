import { IconComponent } from '../shared/icon';
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AGENT_ROLES, COMMANDS, GATES, PREREQS, SKILLS } from '../content';

@Component({
  selector: 'app-introduction-page',
  imports: [RouterLink, IconComponent],
  template: `
    <header class="hero">
      <span class="eyebrow on-dark">AI-driven product development</span>
      <h1>Build products with a team of 15 AI agents – right inside your IDE</h1>
      <p class="hero-lead">The <strong>Agentic Product Development Life Cycle</strong> takes an idea all the way to production monitoring, using the LLM already built into Claude Code, Cursor or GitHub Copilot.</p>
      <p class="hero-lead sub">You approve every important decision, and optional <strong>Jira, Confluence and GitHub</strong> connectors link the agents to your existing tools.</p>
      <div class="row">
        <a class="btn light" routerLink="/installation">Get the agents →</a>
        <a class="btn ghost-light" routerLink="/docs">Read the docs</a>
      </div>
      <ul class="stats" aria-label="Key facts">
        <li><strong>15</strong><span>specialised agents</span></li><li><strong>15</strong><span>lifecycle stages</span></li>
        <li><strong>{{ skills.length }}</strong><span>coding-standard skills</span></li><li><strong>4</strong><span>human approval gates</span></li><li><strong>0</strong><span>API keys needed</span></li>
      </ul>
    </header>
    <section aria-labelledby="why">
      <h2 id="why">Why Agentic PDLC</h2>
      <div class="grid cols">
        <div class="card hover"><div class="icon" aria-hidden="true"><app-icon name="repeat" [size]="24" /></div><h3>End to end</h3><p>One consistent flow across 15 lifecycle stages – requirements, architecture, design, code, review, testing, security, accessibility, CI/CD and monitoring.</p></div>
        <div class="card hover"><div class="icon" aria-hidden="true"><app-icon name="layers" [size]="24" /></div><h3>Specialised agents</h3><p>Each agent has a defined role, inputs, procedure, outputs and quality bar, and hands structured artifacts to the next agent.</p></div>
        <div class="card hover"><div class="icon" aria-hidden="true"><app-icon name="shield" [size]="24" /></div><h3>Human in control</h3><p>Agents work autonomously between approval gates. You approve or reject; production deployment always needs your explicit approval.</p></div>
        <div class="card hover"><div class="icon" aria-hidden="true"><app-icon name="laptop" [size]="24" /></div><h3>Works where you work</h3><p>Claude Code, Cursor or GitHub Copilot, on your existing repository, in any language. No API key, no separate server.</p></div>
      </div>
    </section>

    <section aria-labelledby="prereq">
      <h2 id="prereq">What to install on your machine</h2>
      <p>The agents run inside your IDE, so the setup is small. Python is the only tool the pack itself needs; the rest depends on your project and the integrations you use.</p>
      <div class="card" style="padding:0;overflow:auto">
        <table class="t"><caption class="sr">Software prerequisites</caption>
          <thead><tr><th scope="col">Tool</th><th scope="col">Need</th><th scope="col">Version</th><th scope="col">Why</th><th scope="col">Download</th><th scope="col">Check</th></tr></thead>
          <tbody>@for (p of prereqs; track p.name) {
            <tr><td><strong>{{ p.name }}</strong></td>
              <td><span class="badge" [class.err]="p.level === 'Required'" [class.warn]="p.level === 'Recommended'" [class.idle]="p.level === 'Optional'">{{ p.level }}</span></td>
              <td>{{ p.version }}</td><td>{{ p.why }}</td>
              <td><a [href]="p.url" target="_blank" rel="noopener noreferrer">{{ p.linkText }}</a></td><td><code>{{ p.check }}</code></td></tr>
          }</tbody></table>
      </div>
      <p class="hint">Need help installing or fixing a tool? See <a routerLink="/docs" fragment="troubleshooting">Docs → Troubleshooting</a>.</p>
    </section>

    <section aria-labelledby="arch">
      <h2 id="arch">Architecture – how you start and drive the process</h2>
      <p class="muted">You talk to the <strong>orchestrator</strong> in your IDE chat. The orchestrator is your IDE's LLM following <code>.pdlc/workflow.md</code>; it launches the agents, keeps state in files and stops at gates for you.</p>
      <div class="card diagram">
        <svg viewBox="0 0 1000 560" role="img" aria-labelledby="arch-t arch-d" xmlns="http://www.w3.org/2000/svg">
          <title id="arch-t">Agentic PDLC architecture</title>
          <desc id="arch-d">The user runs slash commands in the IDE chat. The IDE's LLM acts as the orchestrator, launches the 15 agents, which write artifacts and code into the project directory and optionally use Jira, Confluence and GitHub through MCP connectors. At each gate the orchestrator returns to the user for approval or rejection.</desc>
          <defs>
            <marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" style="fill:var(--c-brand)"/></marker>
            <marker id="ar2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" style="fill:var(--c-gate-line)"/></marker>
          </defs>
          <style>
            .b{fill:var(--c-surface);stroke:var(--c-brand);stroke-width:2;rx:14}.h{font:700 15px system-ui,sans-serif;fill:var(--c-brand)}.t{font:13px system-ui,sans-serif;fill:var(--c-text)}.s{font:12px system-ui,sans-serif;fill:var(--c-muted)}
            .l{stroke:var(--c-brand);stroke-width:2.2;fill:none}.g{stroke:var(--c-gate-line);stroke-width:2.2;fill:none;stroke-dasharray:6 4}.n{font:700 13px system-ui,sans-serif;fill:#fff}.nc{fill:#0058ab}.gc{fill:#b45309}
            .chip{fill:var(--c-brand-soft);stroke:var(--c-brand);stroke-width:1;rx:8}.mcp{fill:var(--c-ok-bg);stroke:var(--c-ok);stroke-width:2;rx:14}
          </style>

          <!-- user -->
          <rect class="b" x="15" y="195" width="140" height="95"/><text class="h" x="85" y="226" text-anchor="middle">You</text>
          <text class="t" x="85" y="248" text-anchor="middle">product owner</text><text class="t" x="85" y="266" text-anchor="middle">&amp; team reviewers</text>
          <!-- IDE -->
          <rect class="b" x="215" y="180" width="190" height="125"/><text class="h" x="310" y="208" text-anchor="middle">IDE chat</text>
          <text class="t" x="310" y="230" text-anchor="middle">Claude Code · Cursor</text><text class="t" x="310" y="248" text-anchor="middle">GitHub Copilot</text>
          <text class="s" x="310" y="274" text-anchor="middle">built-in LLM · no API key</text><text class="s" x="310" y="291" text-anchor="middle">/pdlc-* commands</text>
          <!-- orchestrator -->
          <rect class="b" x="465" y="165" width="225" height="155" style="stroke-width:3"/><text class="h" x="577" y="193" text-anchor="middle">Orchestrator</text>
          <text class="t" x="577" y="215" text-anchor="middle">follows .pdlc/workflow.md</text><text class="t" x="577" y="233" text-anchor="middle">plans · sequences · validates</text>
          <text class="t" x="577" y="251" text-anchor="middle">stops at approval gates</text>
          <text class="s" x="577" y="278" text-anchor="middle">state: pdlc-state.json</text><text class="s" x="577" y="295" text-anchor="middle">audit.md · messages.md</text>
          <!-- agents -->
          <rect class="b" x="745" y="20" width="245" height="320"/><text class="h" x="867" y="46" text-anchor="middle">15 specialised agents</text>
          <rect class="chip" x="760" y="60" width="215" height="44"/><text class="t" x="867" y="79" text-anchor="middle">Discover &amp; plan</text><text class="s" x="867" y="96" text-anchor="middle">Codebase · Product Mgr · Bus. Analyst</text>
          <rect class="chip" x="760" y="112" width="215" height="44"/><text class="t" x="867" y="131" text-anchor="middle">Design</text><text class="s" x="867" y="148" text-anchor="middle">Solution · Technical · UI/UX</text>
          <rect class="chip" x="760" y="164" width="215" height="44"/><text class="t" x="867" y="183" text-anchor="middle">Build</text><text class="s" x="867" y="200" text-anchor="middle">Development · Code Review</text>
          <rect class="chip" x="760" y="216" width="215" height="44"/><text class="t" x="867" y="235" text-anchor="middle">Verify</text><text class="s" x="867" y="252" text-anchor="middle">QA · Sec · A11y · Perf · Privacy</text>
          <rect class="chip" x="760" y="268" width="215" height="44"/><text class="t" x="867" y="287" text-anchor="middle">Ship &amp; learn</text><text class="s" x="867" y="304" text-anchor="middle">DevOps · Production Monitoring</text>
          <text class="s" x="867" y="331" text-anchor="middle">parallel where independent</text>
          <!-- project dir -->
          <rect class="b" x="15" y="395" width="440" height="150"/><text class="h" x="235" y="423" text-anchor="middle">Your project directory</text>
          <text class="t" x="35" y="450">pdlc-docs/ – artifacts, state, audit log (files you can edit)</text>
          <text class="t" x="35" y="472">source code, tests, pipelines (your repo, feature branch)</text>
          <text class="t" x="35" y="494">.pdlc/ – workflow, agent definitions, real tools</text>
          <text class="s" x="35" y="520">tools: code quality · secrets · deps · accessibility · logs</text>
          <!-- mcp -->
          <rect class="mcp" x="505" y="395" width="485" height="150"/><text class="h" x="747" y="423" text-anchor="middle" style="fill:var(--c-ok)">MCP connectors (optional)</text>
          <rect class="chip" x="525" y="440" width="130" height="50" style="fill:var(--c-surface);stroke:var(--c-ok)"/><text class="t" x="590" y="470" text-anchor="middle">Jira</text>
          <rect class="chip" x="677" y="440" width="130" height="50" style="fill:var(--c-surface);stroke:var(--c-ok)"/><text class="t" x="742" y="470" text-anchor="middle">Confluence</text>
          <rect class="chip" x="829" y="440" width="140" height="50" style="fill:var(--c-surface);stroke:var(--c-ok)"/><text class="t" x="899" y="470" text-anchor="middle">GitHub</text>
          <text class="s" x="747" y="522" text-anchor="middle">read freely · write only after your confirmation</text>

          <!-- arrows -->
          <path class="l" d="M155 225 H213" marker-end="url(#ar)"/><path class="g" d="M213 270 H157" marker-end="url(#ar2)"/>
          <path class="l" d="M405 225 H463" marker-end="url(#ar)"/><path class="g" d="M463 270 H407" marker-end="url(#ar2)"/>
          <path class="l" d="M690 215 L743 170" marker-end="url(#ar)"/>
          <path class="l" d="M520 320 L300 393" marker-end="url(#ar)"/>
          <path class="l" d="M640 320 L700 393" marker-end="url(#ar)" style="stroke-dasharray:2 3"/>
          <path class="l" d="M867 342 V368 H300 V393" marker-end="url(#ar)"/>
          <!-- numbered badges -->
          <circle class="nc" cx="184" cy="212" r="11"/><text class="n" x="184" y="217" text-anchor="middle">1</text>
          <circle class="nc" cx="434" cy="212" r="11"/><text class="n" x="434" y="217" text-anchor="middle">2</text>
          <circle class="nc" cx="722" cy="180" r="11"/><text class="n" x="722" y="185" text-anchor="middle">3</text>
          <circle class="nc" cx="520" cy="372" r="11"/><text class="n" x="520" y="377" text-anchor="middle">4</text>
          <circle class="nc" cx="690" cy="360" r="11"/><text class="n" x="690" y="365" text-anchor="middle">5</text>
          <circle class="gc" cx="434" cy="284" r="11"/><text class="n" x="434" y="289" text-anchor="middle">6</text>
          <circle class="gc" cx="184" cy="284" r="11"/><text class="n" x="184" y="289" text-anchor="middle">7</text>
        </svg>
        <ol class="legend">
          <li><span class="dot blue">1</span> <strong>You start</strong> in the IDE chat: <code>/pdlc-start &lt;your product idea&gt;</code>.</li>
          <li><span class="dot blue">2</span> The IDE's LLM becomes the <strong>orchestrator</strong>: it reads <code>.pdlc/workflow.md</code>, creates <code>pdlc-docs/</code> and the state file, and plans the run.</li>
          <li><span class="dot blue">3</span> The orchestrator <strong>runs the agents</strong> in dependency order (Claude Code launches independent ones in parallel as sub-agents; Cursor/Copilot run them one after another).</li>
          <li><span class="dot blue">4</span> Agents <strong>write artifacts and code</strong> into your project and run real tools; the orchestrator validates every output.</li>
          <li><span class="dot blue">5</span> Optionally agents use <strong>Jira, Confluence and GitHub</strong> through MCP connectors – with your confirmation before any write.</li>
          <li><span class="dot brown">6</span> At a <strong>gate</strong> the orchestrator stops and shows you a summary with links to the artifacts.</li>
          <li><span class="dot brown">7</span> <strong>You decide</strong>: <code>/pdlc-approve</code> or <code>/pdlc-reject &lt;feedback&gt;</code>. Approve → the run continues; reject → the responsible agents redo their work with your feedback.</li>
        </ol>
      </div>
    </section>

    <section aria-labelledby="flow">
      <h2 id="flow">Workflow and gates</h2>
      <p class="muted">Steps in the same column can run in parallel. <span class="gate-key">◆</span> marks a human approval gate.</p>
      <div class="flow card" role="img" aria-label="Workflow: Codebase Analyst (existing repositories only), Product Manager, Business Analyst, requirements approval, then Solution and Technical Architect in parallel with UI/UX, design approval, Development, Code Review, then QA, Security, Accessibility, Performance and Privacy in parallel, quality approval, DevOps, mandatory production approval, Monitoring.">
        @for (col of flow; track $index) {
          <div class="fcol" aria-hidden="true">
            @for (n of col; track n.t) { <div class="fnode" [class.gate]="n.g" [class.must]="n.m">{{ n.g ? '◆ ' : '' }}{{ n.t }}</div> }
          </div>
          @if (!$last) { <div class="arrow" aria-hidden="true">→</div> }
        }
      </div>
    </section>

    <section aria-labelledby="roles">
      <h2 id="roles">Role of each agent</h2>
      <div class="card" style="padding:0;overflow:auto">
        <table class="t"><caption class="sr">Agents, their roles, outputs, gates and integrations</caption>
          <thead><tr><th scope="col">Agent</th><th scope="col">What it does</th><th scope="col">Outputs</th><th scope="col">Reviewed at gate</th><th scope="col">Connectors (optional)</th></tr></thead>
          <tbody>@for (a of roles; track a.id) {
            <tr><td><strong>{{ a.name }}</strong><br><span class="muted small">{{ a.role }}</span></td><td>{{ a.does }}</td><td>{{ a.outputs }}</td><td>{{ a.gate }}</td><td>{{ a.mcp }}</td></tr>
          }</tbody></table>
      </div>
    </section>

    <section aria-labelledby="skills">
      <h2 id="skills">Skills – coding standards on demand</h2>
      <p class="muted">Agents do the work; <strong>skills</strong> give them (and you) reference knowledge. In Claude Code the pack installs <strong>{{ skills.length }} coding-standard skills</strong>
        in <code>.claude/skills/</code>. Each one switches on automatically when you work on that language, so code is written and reviewed against the same numbered rules.</p>
      <div class="grid cols">
        <div class="card"><h3>Agent vs. skill</h3><p>An <strong>agent</strong> is a worker with its own context, tools and outputs (for example Code Review). A <strong>skill</strong> is a reusable instruction the model loads when it is relevant – it does not run on its own.</p></div>
        <div class="card"><h3>One copy of each standard</h3><p>The skills are thin: they point to <code>.pdlc/standards/&lt;language&gt;.md</code>, so there is a single file to edit. Cursor, Copilot and other assistants read the same files through the agent definitions.</p></div>
        <div class="card"><h3>Precedence</h3><p><strong>1.</strong> your own files in <code>.pdlc/standards/custom/</code> · <strong>2.</strong> the repository's own lint and style configuration · <strong>3.</strong> the baseline rules. A higher level wins and the deviation is noted.</p></div>
        <div class="card"><h3>How they are used</h3><p>Technical Architect picks the standards for the stack, Development follows them, and Code Review cites the rule ID (for example <code>NG-5 (MUST)</code>) for every violation. A violated MUST rule is a high finding.</p></div>
      </div>
      <h3 style="margin-top:22px">Available skills</h3>
      <div class="grid cols skills">
        @for (s of skills; track s.id) {
          <div class="card hover skill"><div class="icon" aria-hidden="true"><app-icon [name]="s.icon" [size]="22" /></div>
            <div><h3>{{ s.name }}</h3><p class="small muted"><code>pdlc-standards-{{ s.id }}</code></p>
              <p class="small">{{ s.rules }} rules · IDs <code>{{ s.prefix }}-n</code></p><p class="small muted">{{ s.applies }}</p></div></div>
        }
      </div>
      <p class="hint">The standards are general baselines drafted for this pack – have your engineering leads review and adapt them, or add your own under <code>custom/</code>. Only Python is checked by bundled tools; for other languages the project's own linters do the enforcing. Details: <a routerLink="/docs" fragment="standards">Docs → Coding standards</a>.</p>
    </section>

    <section aria-labelledby="approve">
      <h2 id="approve">Do I approve manually? <span class="yes">Yes.</span></h2>
      <div class="callout" role="note">
        <strong>You invoke <code>/pdlc-approve</code> or <code>/pdlc-reject &lt;feedback&gt;</code> yourself in the IDE chat.</strong>
        Agents never approve their own work. At every enabled gate the run <em>stops and waits</em> for your decision. After you approve, the orchestrator continues automatically – you
        only need <code>/pdlc-next</code> to resume after a break, a new chat session or a failure. <code>/pdlc-reject</code> requires feedback, because that text is handed to the agents who redo the work.
        The <strong>production deployment gate is mandatory</strong> and can never be switched off; the other three gates can be turned off when you run <code>/pdlc-start</code> (they are then auto-approved and logged in the audit file).
      </div>
      <div class="callout" role="note" style="margin-top:12px">
        <strong>Open questions:</strong> the Business Analyst lists gaps as numbered questions (<code>Q-1</code>, <code>Q-2</code> …) in <code>requirement_gaps.md</code>. Answer them with
        <code>/pdlc-answer Q-1: &lt;answer&gt;; Q-2: &lt;answer&gt;</code> – only the Business Analyst re-runs to apply your answers. Blocking questions must be answered (or explicitly accepted as assumptions) before you approve the requirements gate.
      </div>
      <h3 style="margin-top:16px">Approval gates</h3>
      <div class="card" style="padding:0;overflow:auto">
        <table class="t"><caption class="sr">Approval gates</caption>
          <thead><tr><th scope="col">Gate</th><th scope="col">Comes after</th><th scope="col">The question you answer</th><th scope="col">If you reject</th><th scope="col">Can be disabled?</th></tr></thead>
          <tbody>@for (g of gates; track g.id) {
            <tr><td><strong>◆ {{ g.title }}</strong></td><td>{{ g.after }}</td><td>{{ g.you }}</td><td>{{ g.onReject }}</td><td>{{ g.mandatory ? 'No – always required' : 'Yes' }}</td></tr>
          }</tbody></table>
      </div>
      <h3 style="margin-top:16px">Commands you type</h3>
      <div class="card" style="padding:0;overflow:auto">
        <table class="t"><caption class="sr">Commands</caption>
          <thead><tr><th scope="col">Command</th><th scope="col">When</th><th scope="col">What happens</th></tr></thead>
          <tbody>@for (c of commands; track c.cmd) { <tr><td><code>{{ c.cmd }}</code></td><td>{{ c.who }}</td><td>{{ c.what }}</td></tr> }</tbody></table>
      </div>
    </section>

    <section aria-labelledby="mcp">
      <h2 id="mcp">Connecting Jira, Confluence and GitHub (MCP)</h2>
      <p>The pack installs ready-to-use <strong>MCP connector templates</strong> for Jira + Confluence (Atlassian) and GitHub:
        <code>.mcp.json</code> (Claude Code), <code>.cursor/mcp.json</code> (Cursor), <code>.vscode/mcp.json</code> (Copilot). They contain <strong>no credentials</strong>.</p>
      <div class="grid cols">
        <div class="card hover"><div class="icon" aria-hidden="true"><app-icon name="kanban" [size]="24" /></div><h3>Jira</h3><p>Business Analyst creates epics and stories from the approved user stories; QA, Security and Accessibility file defects; Monitoring files improvement items.</p></div>
        <div class="card hover"><div class="icon" aria-hidden="true"><app-icon name="book" [size]="24" /></div><h3>Confluence</h3><p>Agents read your existing standards and publish the PRD, architecture, technical spec and release notes after the relevant gate is approved.</p></div>
        <div class="card hover"><div class="icon" aria-hidden="true"><app-icon name="branch" [size]="24" /></div><h3>GitHub</h3><p>Development pushes the feature branch and opens the pull request; Code Review posts review comments; DevOps commits pipelines. Never pushes to the default branch or triggers production deploys.</p></div>
      </div>
      <h3 style="margin-top:16px">Set-up during installation – and skippable</h3>
      <div class="card">
        <ol class="steps">
          <li>Run <code>python install.py</code>. It asks <strong>which AI assistant you use</strong> (Claude Code, Cursor, GitHub Copilot, other, or all) and the project folder.</li>
          <li>It then asks whether to <strong>set up the connectors now or skip</strong>. If you continue, you choose per system:
            <ul>
              <li><strong>Jira / Confluence:</strong> browser sign-in (OAuth, no token) – or an <strong>API token / Personal Access Token (PAT)</strong> (Cloud: email + API token; Server / Data Center: PAT).</li>
              <li><strong>GitHub:</strong> a personal access token (fine-grained, least privilege).</li>
            </ul>
            Tokens are typed into a <em>hidden</em> prompt, can be tested against the service, and are saved in <strong>your user environment</strong> – never in the project, never in the chat.</li>
          <li><strong>Skipped it?</strong> No problem – run <code>python .pdlc/tools/pdlc_setup.py mcp</code> at any time (check with <code>… status</code>, remove with <code>… remove</code>), then restart your IDE.</li>
        </ol>
      </div>
      <ul>
        <li><strong>Read freely, write only with your confirmation:</strong> before any create / update / comment / publish / push the agent shows a preview and waits for “yes”. Every external write is recorded in <code>pdlc-docs/audit.md</code>.</li>
        <li><strong>Optional:</strong> without connectors the agents keep everything in local files. Install without connector templates using <code>--no-mcp</code>.</li>
        <li><strong>Use:</strong> <code>/pdlc-connectors</code> (what is available), <code>/pdlc-publish jira|confluence|github</code>. More in <a routerLink="/docs" fragment="integrations">Docs → Integrations</a>.</li>
      </ul>
    </section>



    <section aria-labelledby="limits">
      <h2 id="limits">Good to know</h2>
      <ul>
        <li>The workflow is driven by your IDE's LLM following <code>.pdlc/workflow.md</code>; gates are enforced by instruction and the state file. Review <code>pdlc-docs/audit.md</code> as you would any AI-assisted work.</li>
        <li>Automated accessibility and security checks are partial – not a conformance or certification statement.</li>
        <li>Generated content is a draft. Review and validate it before sharing externally, and involve Legal, Compliance or the Data Privacy Officer for regulated data. Do not put secrets or confidential client data into tickets or pages.</li>
        <li>The MCP connector configurations are templates; confirm them against the vendors' current documentation for your IDE version.</li>
      </ul>
    </section>

    <p style="margin-top:24px"><a class="btn primary" routerLink="/installation">Get the agents →</a> <a class="btn" routerLink="/docs">Read the docs</a></p>`,
  styles: [`
    .hero { background: var(--grad); color: #fff; border-radius: 24px; padding: clamp(28px, 5vw, 56px); position: relative; overflow: hidden; box-shadow: var(--shadow-lg) }
    .hero::after { content: ''; position: absolute; right: -80px; top: -80px; width: 340px; height: 340px; border-radius: 50%; background: radial-gradient(circle, rgba(255,255,255,.22), transparent 65%) }
    .hero h1, .hero-lead { text-wrap: balance } .hero-lead { text-wrap: pretty }
    .hero-lead { line-height: 1.6; margin: 0 0 10px } .hero-lead.sub { opacity: .88; font-size: 17px }
    .hero h1 { color: #fff; max-width: min(860px, 100%); margin-bottom: 14px; position: relative } .hero-lead { font-size: 18px; max-width: 780px; opacity: .95; position: relative }
    .hero .row { position: relative; margin-top: 18px } .eyebrow.on-dark { background: rgba(255,255,255,.18); color: #fff }
    .stats { list-style: none; display: flex; gap: 14px; flex-wrap: wrap; padding: 0; margin: 28px 0 0; position: relative }
    .stats li { background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.28); border-radius: 14px; padding: 10px 18px; display: grid; min-width: 130px; backdrop-filter: blur(4px) }
    .stats strong { font-size: 28px; line-height: 1.1 } .stats span { font-size: 13px; opacity: .9 }
    section { margin-top: 48px; scroll-margin-top: 80px } .cols { grid-template-columns: repeat(auto-fit, minmax(min(250px, 100%), 1fr)) }
    .flow { display: flex; align-items: center; gap: 10px; overflow-x: auto; padding: 22px } .fcol { display: flex; flex-direction: column; gap: 10px }
    .fnode { border: 1.5px solid var(--c-border); border-radius: 12px; padding: 10px 14px; background: var(--c-surface); font-size: 14px; white-space: nowrap; font-weight: 600; box-shadow: var(--shadow) }
    .fnode.gate { border: 2px dashed var(--c-gate-line); background: var(--c-gate-bg) } .fnode.must { background: var(--c-warn-bg); border-style: solid }
    .arrow { font-size: 20px; color: var(--c-muted) } .gate-key { color: var(--c-gate-line); font-weight: 700 }
    .diagram svg { width: 100%; height: auto; min-width: 760px } .diagram { overflow-x: auto }
    .legend { list-style: none; padding: 0; margin: 16px 0 0; display: grid; gap: 8px } .dot { display: inline-block; width: 24px; height: 24px; line-height: 24px; text-align: center; border-radius: 50%; color: #fff; font-weight: 700; font-size: 13px; margin-right: 8px }
    .dot.blue { background: #0058ab } .dot.brown { background: #b45309 } .yes { color: var(--c-ok) }
    .skill { display: flex; gap: 12px; align-items: flex-start } .skill h3 { margin: 0 0 2px; font-size: 16px } .skill p { margin: 2px 0 }
    td code { white-space: normal; word-break: break-word }
  `],
})
export class IntroductionPage {
  prereqs = PREREQS; roles = AGENT_ROLES; skills = SKILLS; gates = GATES; commands = COMMANDS;
  flow: { t: string; g?: boolean; m?: boolean }[][] = [
    [{ t: 'Codebase Analyst (existing repos only)' }], [{ t: 'Product Manager' }], [{ t: 'Business Analyst' }], [{ t: 'Requirements approval', g: true }],
    [{ t: 'Solution Architect → Technical Architect' }, { t: 'UI/UX Designer' }], [{ t: 'Design approval', g: true }],
    [{ t: 'Development' }], [{ t: 'Code Review' }], [{ t: 'QA' }, { t: 'Security' }, { t: 'Accessibility' }, { t: 'Performance' }, { t: 'Privacy' }],
    [{ t: 'Quality approval', g: true }], [{ t: 'DevOps' }], [{ t: 'Production approval (mandatory)', g: true, m: true }], [{ t: 'Monitoring' }],
  ];
}
