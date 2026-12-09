import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { ApiService } from './api.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App implements OnInit {
  private api = inject(ApiService);
  offline = signal(false);
  dark = signal(false);
  menu = signal(false);

  ngOnInit() {
    const saved = localStorage.getItem('pdlc_theme');
    this.apply(saved ? saved === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches);
    this.api.health().subscribe({ error: () => this.offline.set(true) });
  }
  toggleTheme() { this.apply(!this.dark()); localStorage.setItem('pdlc_theme', this.dark() ? 'dark' : 'light'); }
  private apply(d: boolean) { this.dark.set(d); document.documentElement.setAttribute('data-theme', d ? 'dark' : 'light'); }
}
