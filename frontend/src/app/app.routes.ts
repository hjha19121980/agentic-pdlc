import { Routes } from '@angular/router';



export const routes: Routes = [

  { path: '', pathMatch: 'full', redirectTo: 'introduction' },

  { path: 'introduction', title: 'Introduction – Agentic PDLC', loadComponent: () => import('./pages/introduction-page').then((m) => m.IntroductionPage) },

  { path: 'installation', title: 'Installation – Agentic PDLC', loadComponent: () => import('./pages/download-page').then((m) => m.DownloadPage) },

  { path: 'agents', title: 'Agents â€“ Agentic PDLC', loadComponent: () => import('./pages/agents-page').then((m) => m.AgentsPage) },

  { path: 'docs', title: 'Docs – Agentic PDLC', loadComponent: () => import('./pages/docs-page').then((m) => m.DocsPage) },
  { path: '**', redirectTo: 'introduction' },

];

