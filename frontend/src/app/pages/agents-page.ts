import { Component, OnInit, inject, signal } from '@angular/core';
import { ApiService } from '../api.service';
import { Catalog } from '../models';

@Component({
  selector: 'app-agents-page',
  template: `
    <span class="eyebrow">The team</span>
    <h1>Agents &amp; lifecycle</h1>
    <p class="lead">15 specialised agents cover the 15 core PDLC stages plus three optional ones: codebase discovery, performance testing and privacy review. Agents share context through artifacts and exchange messages.</p>
    @if (cat(); as c) {
      <h2>Lifecycle stages</h2>
      <ol class="stages">
        @for (s of c.stages; track s.name; let i = $index) { <li><span class="n">{{ i + 1 }}</span><div><strong>{{ s.name }}</strong><div class="muted small">{{ names(s.agents) }}</div></div></li> }
      </ol>
      <h2 style="margin-top:24px">Approval gates</h2>
      <div class="row">
        @for (g of c.gates; track g.id) { <span class="badge" [class.warn]="g.mandatory" [class.info]="!g.mandatory">{{ g.title }}{{ g.mandatory ? ' (mandatory)' : '' }}</span> }
      </div>
      <h2 style="margin-top:24px">Agent catalogue</h2>
      <div class="grid cards">
        @for (a of c.agents; track a.id) {
          <article class="card hover">
            <h3>{{ a.name }}</h3>
            <p class="muted small">{{ a.role }}</p>
            <p class="small"><strong>Stages:</strong> {{ a.stages.join(', ') }}</p>
            <p class="small"><strong>Depends on:</strong> {{ a.depends_on.length ? names(a.depends_on) : '— (entry point)' }}</p>
            @if (a.tools.length) { <p class="small"><strong>Real tools:</strong> {{ a.tools.join(', ') }}</p> }
            <details><summary>Responsibilities</summary><ul class="small">@for (r of a.responsibilities; track r) { <li>{{ r }}</li> }</ul></details>
            <details><summary>Outputs ({{ a.outputs.length }})</summary><ul class="small">@for (o of a.outputs; track o.key) { <li>{{ o.title }} <span class="muted">({{ o.format }})</span></li> }</ul></details>
          </article>
        }
      </div>
    }`,
  styles: [`.lead { font-size: 18px; color: var(--c-muted); max-width: 820px } h2 { margin-top: 36px }
    .cards { grid-template-columns: repeat(auto-fill, minmax(min(330px, 100%), 1fr)) }
    .stages { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(min(280px, 100%), 1fr)); gap: 10px }
    .stages li { display: flex; gap: 12px; align-items: center; background: var(--c-surface); border: 1px solid var(--c-border); border-radius: 12px; padding: 10px 14px }
    .n { flex: none; width: 30px; height: 30px; border-radius: 50%; background: var(--grad); color: #fff; font-weight: 700; font-size: 13px; display: grid; place-items: center }
    details { margin-top: 6px } summary { font-weight: 600; color: var(--c-brand) } ul { margin: 6px 0 }`],
})
export class AgentsPage implements OnInit {
  private api = inject(ApiService);
  cat = signal<Catalog | null>(null);
  ngOnInit() { this.api.catalog().subscribe((c) => this.cat.set(c)); }
  names = (ids: string[]) => ids.map((i) => this.cat()?.agents.find((a) => a.id === i)?.name ?? i).join(', ');
}
