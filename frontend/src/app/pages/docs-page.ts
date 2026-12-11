import { Component, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { COMMANDS, FAQ, GLOSSARY, TROUBLE } from '../content';

@Component({
  selector: 'app-docs-page',
  imports: [RouterLink],
  template: `
    <span class="eyebrow">Documentation</span>
    <h1>Docs</h1>
    <p class="lead">Setup, commands, definitions, FAQ and troubleshooting for the Agentic PDLC agents.</p>
    <div class="layout">
      <nav class="toc card" aria-label="Documentation sections">
        <strong>On this page</strong>
        <ul>@for (s of sections; track s.id) { <li><a routerLink="/docs" [fragment]="s.id">{{ s.label }}</a></li> }</ul>
      </nav>

      <div class="body">
        <div class="card search">
          <label for="q">Search FAQ, glossary and troubleshooting</label>
          <input id="q" type="search" [value]="q()" (input)="q.set($any($event.target).value)" placeholder="e.g. token, python, gate, approve" />
          @if (q()) { <p class="hint" role="status">{{ faqF().length }} FAQ · {{ glossF().length }} definitions · {{ troubleF().length }} troubleshooting matches</p> }
        </div>

        <section id="quickstart" aria-labelledby="h-quick">
          <h2 id="h-quick">Quick start</h2>
          <ol class="steps">
            <li><strong>Install the prerequisites</strong> (Git, Python, an AI IDE – see <a routerLink="/docs" fragment="prereq">downloads</a>).</li>
            <li><strong>Download</strong> the installer and pack from the <a routerLink="/installation">Installation</a> page.</li>
            <li><strong>Run the installer</strong> and answer the questions: <pre tabindex="0">python install.py</pre></li>
            <li><strong>Open the project in your IDE</strong> and run <code>/pdlc-start &lt;your product idea&gt;</code>.</li>
            <li>At each gate read the files in <code>pdlc-docs/</code>, then <code>/pdlc-approve</code> or <code>/pdlc-reject &lt;feedback&gt;</code>.</li>
          </ol>
        </section>

        <section id="prereq" aria-labelledby="h-pre">
          <h2 id="h-pre">Installing the prerequisites</h2>
          <p>The full list of required and optional tools, with versions and why each is needed, is on the <a routerLink="/introduction" fragment="prereq">Introduction page</a>. Below are the install steps and download links. Check each tool in a <em>new</em> terminal after installing (Windows: reopen PowerShell / Command Prompt).</p>
          <h3>Download and verify</h3>
          <ul>
            <li><strong>Python:</strong> download from <a href="https://www.python.org/downloads/" target="_blank" rel="noopener noreferrer">python.org/downloads</a>. On Windows tick “Add python.exe to PATH”. Alternative on Windows: <code>winget install Python.Python.3.12</code>.</li>
            <li><strong>Node.js:</strong> download the LTS installer from <a href="https://nodejs.org/en/download" target="_blank" rel="noopener noreferrer">nodejs.org/en/download</a>. Alternative on Windows: <code>winget install OpenJS.NodeJS.LTS</code>.</li>
            <li><strong>Git:</strong> <a href="https://git-scm.com/downloads" target="_blank" rel="noopener noreferrer">git-scm.com/downloads</a> · Windows: <code>winget install Git.Git</code>.</li>
            <li>Verify in a new terminal: <code>python --version</code> (Windows alternative: <code>py --version</code>), <code>node --version</code>, <code>git --version</code>.</li>
            <li>Corporate machine? Your IT software catalogue or proxy may control installations – ask your IT service desk if a download is blocked.</li>
          </ul>
        </section>

        <section id="installer" aria-labelledby="h-inst">
          <h2 id="h-inst">The installer – what it asks</h2>
          <p>Run <code>python install.py</code> without arguments for the guided mode:</p>
          <ol class="steps">
            <li><strong>Which AI assistant do you use?</strong> Claude Code, Cursor, GitHub Copilot, another assistant (AGENTS.md) or all. Several can be chosen, e.g. <code>1,3</code>.</li>
            <li><strong>Which project folder?</strong> (default: the current folder)</li>
            <li><strong>Connect Jira, Confluence and GitHub now?</strong> <em>Set up now</em> or <em>Skip for now</em> (default). If you continue, per system:
              <ul>
                <li>Jira / Confluence: <em>browser sign-in</em> (no token), <em>API token / PAT</em>, or <em>skip</em>. For tokens: Cloud or Server/Data Center, the site URL(s), your email (Cloud) and the token (hidden input).</li>
                <li>GitHub: <em>enter a token</em> or <em>skip</em>.</li>
                <li>Optional connection test; the token is only sent to the URL you typed.</li>
              </ul></li>
          </ol>
          <p><strong>Non-interactive:</strong> <code>python install.py --ide claude-code --target . --setup-mcp skip</code> · offline: add <code>--zip pack.zip</code> · preview: <code>--dry-run</code> · no connectors at all: <code>--no-mcp</code> · overwrite changed files: <code>--force</code>.</p>
          <div class="callout">Tokens are <strong>never</strong> written into the project. They are saved in your user environment (Windows: user environment variables · macOS/Linux: <code>~/.pdlc/env.sh</code>, mode 600). The MCP files only contain variable names like <code>\${{ '{' }}JIRA_API_TOKEN{{ '}' }}</code>.</div>
        </section>

        <section id="commands" aria-labelledby="h-cmd">
          <h2 id="h-cmd">Command reference</h2>
          <div class="card" style="padding:0;overflow:auto">
            <table class="t"><caption class="sr">Slash commands</caption>
              <thead><tr><th scope="col">Command</th><th scope="col">Who / when</th><th scope="col">What it does</th></tr></thead>
              <tbody>@for (c of commands; track c.cmd) { <tr><td><code>{{ c.cmd }}</code></td><td>{{ c.who }}</td><td>{{ c.what }}</td></tr> }</tbody></table>
          </div>
          <h3>Terminal tools (no AI needed)</h3>
          <div class="card" style="padding:0;overflow:auto">
            <table class="t"><thead><tr><th scope="col">Command</th><th scope="col">Purpose</th></tr></thead><tbody>
              <tr><td><code>python .pdlc/tools/pdlc_setup.py mcp</code></td><td>Set up (or change) Jira / Confluence / GitHub connectors; every step skippable</td></tr>
              <tr><td><code>python .pdlc/tools/pdlc_setup.py status</code></td><td>Show which connectors are configured (never prints secrets)</td></tr>
              <tr><td><code>python .pdlc/tools/pdlc_setup.py remove</code></td><td>Delete stored tokens from your user environment</td></tr>
              <tr><td><code>python .pdlc/tools/pdlc_tools.py review|secrets|deps|a11y|logs|pii|load …</code></td><td>Real analysis tools used by the agents (pii = personal-data screening with redacted values; load = simple HTTP load test, local/private targets only by default)</td></tr>
            </tbody></table>
          </div>
        </section>

        <section id="integrations" aria-labelledby="h-int">
          <h2 id="h-int">Integrations – Jira, Confluence, GitHub (MCP)</h2>
          <p>Connectors are optional. Agents <strong>read freely and write only after your explicit confirmation</strong> and after the relevant gate is approved; each write is logged in <code>pdlc-docs/audit.md</code>.</p>
          <h3>Option A – browser sign-in (Jira / Confluence, no token)</h3>
          <ol>
            <li>Install the pack (default connector entry is the official Atlassian remote MCP server).</li>
            <li>Claude Code: run <code>/mcp</code> → <em>atlassian</em> → Authenticate. Cursor: Settings → MCP → log in. VS Code: open <code>.vscode/mcp.json</code> → <em>Start</em> on the server.</li>
            <li>Choose your Atlassian site and approve access in the browser. Your Atlassian admin may need to allow the connector.</li>
          </ol>
          <h3>Option B – API token / PAT</h3>
          <ol>
            <li>Create a token: Atlassian Cloud <a href="https://id.atlassian.com/manage-profile/security/api-tokens" target="_blank" rel="noopener noreferrer">API token</a> (used with your email) or a Server / Data Center <a href="https://confluence.atlassian.com/enterprise/using-personal-access-tokens-1026032365.html" target="_blank" rel="noopener noreferrer">Personal Access Token</a>. Use the least permissions that work.</li>
            <li>Install <a href="https://docs.astral.sh/uv/getting-started/installation/" target="_blank" rel="noopener noreferrer">uv</a> (provides <code>uvx</code>).</li>
            <li>Run <code>python .pdlc/tools/pdlc_setup.py mcp</code> and choose the token option. Restart the IDE.</li>
          </ol>
          <p class="hint">The token-based connector uses the open-source community server <em>mcp-atlassian</em>, not an Atlassian product. Check your organisation's policy on third-party MCP servers before using it.</p>
          <h3>GitHub</h3>
          <ol>
            <li>Create a <a href="https://github.com/settings/personal-access-tokens" target="_blank" rel="noopener noreferrer">fine-grained personal access token</a> limited to the repositories you need (contents, pull requests, issues as required).</li>
            <li>Run <code>python .pdlc/tools/pdlc_setup.py mcp</code> and enter it in the hidden prompt. Restart the IDE.</li>
          </ol>
          <div class="callout"><strong>Never paste a token, password or key into the AI chat.</strong> If it happened, revoke it immediately and create a new one. The agents are instructed never to ask for or repeat secrets.</div>
          <p class="hint">The connector templates follow the vendors' public documentation but IDE and server versions change – if a connector does not start, check the IDE's MCP view and the vendors' current docs (<a href="https://github.com/github/github-mcp-server" target="_blank" rel="noopener noreferrer">GitHub MCP server</a>, <a href="https://www.atlassian.com/platform/remote-mcp-server" target="_blank" rel="noopener noreferrer">Atlassian remote MCP server</a>).</p>
        </section>

        <section id="standards" aria-labelledby="h-std">
          <h2 id="h-std">Coding standards</h2>
          <p>The pack ships baseline coding standards in <code>.pdlc/standards/</code>. Each rule has an ID and a severity: <strong>MUST</strong> blocks the review, <strong>SHOULD</strong> is a medium finding, <strong>MAY</strong> is a suggestion.</p>
          <div class="card" style="padding:0;overflow:auto"><table class="t"><caption class="sr">Available coding standards</caption><thead><tr><th scope="col">Language / framework</th><th scope="col">Rule prefix</th><th scope="col">Applies to</th><th scope="col">Typical tooling</th></tr></thead><tbody>
            <tr><td><strong>Python</strong></td><td><code>PY</code></td><td>*.py</td><td>ruff/flake8, black, mypy, pytest</td></tr>
            <tr><td><strong>Java</strong></td><td><code>JV</code></td><td>*.java</td><td>Checkstyle, SpotBugs, JUnit 5</td></tr>
            <tr><td><strong>C# / .NET</strong></td><td><code>CS</code></td><td>*.cs</td><td>dotnet format, Roslyn analyzers, xUnit</td></tr>
            <tr><td><strong>Go</strong></td><td><code>GO</code></td><td>*.go</td><td>gofmt, golangci-lint, go test -race</td></tr>
            <tr><td><strong>JavaScript</strong></td><td><code>JS</code></td><td>*.js, *.mjs</td><td>ESLint, Prettier, Jest/Vitest</td></tr>
            <tr><td><strong>TypeScript</strong></td><td><code>TS</code></td><td>*.ts, *.tsx</td><td>tsc --noEmit, typescript-eslint</td></tr>
            <tr><td><strong>Angular</strong></td><td><code>NG</code></td><td>Angular projects</td><td>angular-eslint, ng lint / build / test</td></tr>
            <tr><td><strong>React</strong></td><td><code>RE</code></td><td>React projects</td><td>ESLint react-hooks / jsx-a11y, Testing Library</td></tr>
            <tr><td><strong>C</strong></td><td><code>C</code></td><td>*.c, *.h</td><td>clang-tidy, cppcheck, sanitizers</td></tr>
            <tr><td><strong>C++</strong></td><td><code>CPP</code></td><td>*.cpp, *.hpp</td><td>clang-tidy, cppcheck, sanitizers</td></tr>
          </tbody></table></div>
          <ol class="steps">
            <li><strong>Codebase Analyst</strong> detects the languages and frameworks and lists the matching standards in <code>codebase_inventory.json</code>.</li>
            <li><strong>Technical Architect</strong> selects the standards for the stack and names them in the technical specification.</li>
            <li><strong>Development</strong> reads and follows them. <strong>Code Review</strong> checks the diff and cites the rule ID, for example <code>PY-6 (MUST)</code>.</li>
          </ol>
          <p><strong>Claude Code:</strong> each standard is also installed as a skill (<code>.claude/skills/pdlc-standards-&lt;language&gt;/</code>). The skills are thin: they trigger when you work on that language, then point to the single copy in <code>.pdlc/standards/</code>, so your <code>custom/</code> overrides still apply.</p>
          <p><strong>Precedence:</strong> your own standards in <code>.pdlc/standards/custom/</code> (never overwritten by the installer) → the repository's own lint and style configuration → the baseline files.</p>
          <div class="callout warn"><strong>Please review before relying on them.</strong> The baselines are general good practice drafted for this pack – have your engineering leads review and adapt them. Only Python is checked by bundled tools; for other languages enforcement comes from the project's own linters, formatters and test runners.</div>
        </section>

        <section id="folders" aria-labelledby="h-fold">
          <h2 id="h-fold">What gets installed – folder reference</h2>
          <div class="card" style="padding:0;overflow:auto"><table class="t"><thead><tr><th scope="col">Path</th><th scope="col">Purpose</th></tr></thead><tbody>
            <tr><td><code>.pdlc/workflow.md</code></td><td>The orchestration protocol the IDE's LLM follows</td></tr>
            <tr><td><code>.pdlc/agents/*.md</code></td><td>The 15 agent definitions (inputs, procedure, outputs, rules)</td></tr>
            <tr><td><code>.pdlc/standards/</code></td><td>Baseline coding standards per language (Python, Java, C#, Go, JavaScript, TypeScript, Angular, React, C, C++) and a <code>custom/</code> folder for your own</td></tr>
            <tr><td><code>.pdlc/tools/</code></td><td>Real analysis tools and the connector setup script</td></tr>
            <tr><td><code>.claude/agents, .claude/commands, CLAUDE.md, .mcp.json</code></td><td>Claude Code sub-agents, slash commands, rules and connectors</td></tr>
            <tr><td><code>.cursor/rules, .cursor/commands, .cursor/mcp.json</code></td><td>Cursor rules, commands and connectors</td></tr>
            <tr><td><code>.github/agents, .github/prompts, copilot-instructions.md, .vscode/mcp.json</code></td><td>Copilot custom agents, prompt files, instructions and connectors</td></tr>
            <tr><td><code>AGENTS.md</code></td><td>Generic entry point for other assistants</td></tr>
            <tr><td><code>pdlc-docs/</code></td><td>Created at run time: artifacts (00-context … 14-privacy-compliance), <code>pdlc-state.json</code>, <code>audit.md</code>, <code>messages.md</code></td></tr>
          </tbody></table></div>
        </section>

        <section id="glossary" aria-labelledby="h-gl">
          <h2 id="h-gl">Definitions</h2>
          <dl class="gloss">@for (t of glossF(); track t.term) { <dt>{{ t.term }}</dt><dd>{{ t.def }}</dd> } @empty { <p class="muted">No definitions match.</p> }</dl>
        </section>

        <section id="faq" aria-labelledby="h-faq">
          <h2 id="h-faq">FAQ</h2>
          @for (f of faqF(); track f.q) { <details class="card qa hover"><summary>{{ f.q }}</summary><p>{{ f.a }}</p></details> } @empty { <p class="muted">No questions match.</p> }
        </section>

        <section id="troubleshooting" aria-labelledby="h-tr">
          <h2 id="h-tr">Troubleshooting</h2>
          <p class="muted">Find your symptom, then follow the steps in order. Start with <code>/pdlc-status</code> and <code>pdlc-docs/audit.md</code> – they show what the agents did.</p>
          @for (t of troubleF(); track t.id) {
            <details class="card qa hover" [id]="'t-' + t.id">
              <summary>{{ t.symptom }}</summary>
              <p class="small"><strong>Likely cause:</strong> {{ t.cause }}</p>
              <ol>@for (s of t.steps; track s) { <li>{{ s }}</li> }</ol>
              @if (t.link) { <p><a class="btn small" [href]="t.link.url" target="_blank" rel="noopener noreferrer">{{ t.link.text }} ↗</a></p> }
            </details>
          } @empty { <p class="muted">No troubleshooting entries match.</p> }
          <div class="card">
            <h3>Still stuck?</h3>
            <p>Collect: your OS, IDE and version, <code>python --version</code>, the output of <code>python .pdlc/tools/pdlc_setup.py status</code>, and the last lines of <code>pdlc-docs/audit.md</code> (remove anything confidential). Share them with your team's platform owner. For legal, security or data-privacy questions contact Legal, Compliance or your Data Privacy Officer.</p>
          </div>
        </section>
      </div>
    </div>`,
  styles: [`
    .lead { font-size: 18px; color: var(--c-muted) } .layout { display: grid; grid-template-columns: 230px minmax(0, 1fr); gap: 28px; align-items: start; margin-top: 8px }
    .toc { position: sticky; top: 84px; padding: 16px } .toc ul { list-style: none; padding: 0; margin: 8px 0 0 } .toc li a { display: block; padding: 6px 10px; border-radius: 8px; text-decoration: none; font-size: 14.5px; font-weight: 600; color: var(--c-muted) } .toc li a:hover { background: var(--c-brand-soft); color: var(--c-brand) }
    section { margin-top: 44px; scroll-margin-top: 84px } .search { margin-bottom: 8px }
    .qa { margin: 10px 0; padding: 4px 18px; box-shadow: none } .qa summary { font-weight: 650; padding: 12px 0; list-style: none; display: flex; justify-content: space-between; gap: 12px } .qa summary::after { content: '+'; color: var(--c-brand); font-size: 22px; line-height: 1 } .qa[open] summary::after { content: '–' } .qa summary::-webkit-details-marker { display: none }
    .qa p, .qa ol { margin: 4px 0 14px } .gloss { display: grid; grid-template-columns: max-content 1fr; gap: 10px 22px } .gloss dt { font-weight: 700; color: var(--c-brand) } .gloss dd { margin: 0 }
    .callout { margin: 14px 0 }
    @media (max-width: 900px) { .layout { grid-template-columns: 1fr } .toc { position: static } .gloss { grid-template-columns: 1fr } }`],
})
export class DocsPage {
  commands = COMMANDS;
  q = signal('');
  sections = [
    { id: 'quickstart', label: 'Quick start' }, { id: 'prereq', label: 'Installing prerequisites' }, { id: 'installer', label: 'The installer' },
    { id: 'commands', label: 'Command reference' }, { id: 'integrations', label: 'Integrations (MCP)' }, { id: 'standards', label: 'Coding standards' }, { id: 'folders', label: 'Folder reference' },
    { id: 'glossary', label: 'Definitions' }, { id: 'faq', label: 'FAQ' }, { id: 'troubleshooting', label: 'Troubleshooting' },
  ];
  private m = (...t: string[]) => t.join(' ').toLowerCase().includes(this.q().trim().toLowerCase());
  faqF = () => FAQ.filter((f) => this.m(f.q, f.a));
  glossF = () => GLOSSARY.filter((g) => this.m(g.term, g.def));
  troubleF = () => TROUBLE.filter((t) => this.m(t.symptom, t.cause, t.steps.join(' ')));
}
