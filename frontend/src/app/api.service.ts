import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Catalog } from './models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);
  catalog = () => this.http.get<Catalog>('/api/agents');
  health = () => this.http.get<{ status: string }>('/api/health');
}
