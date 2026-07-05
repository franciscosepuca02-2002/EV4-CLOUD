import { Injectable, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { environment } from '../../environments/environment';

const API = environment.apiUrl;

export interface TokenOut {
  access_token: string;
  token_type: string;
  nombre: string;
  es_admin: boolean;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);

  readonly token = signal<string | null>(localStorage.getItem('token'));
  readonly nombre = signal<string | null>(localStorage.getItem('nombre'));
  readonly esAdmin = signal<boolean>(localStorage.getItem('esAdmin') === 'true');
  readonly isLoggedIn = computed(() => !!this.token());

  registro(data: { nombre: string; email: string; telefono?: string; password: string }) {
    return this.http.post(`${API}/usuarios/registro`, data);
  }

  validar(email: string, codigo: string) {
    return this.http.post(`${API}/usuarios/validar`, { email, codigo });
  }

  login(email: string, password: string): Observable<TokenOut> {
    return this.http
      .post<TokenOut>(`${API}/usuarios/login`, { email, password })
      .pipe(tap((res) => this.setSession(res)));
  }

  logout() {
    // JWT es stateless: avisamos al backend (auditoría) y limpiamos el token localmente.
    this.http.post(`${API}/usuarios/logout`, {}).subscribe({ error: () => {} });
    this.clear();
  }

  private setSession(res: TokenOut) {
    localStorage.setItem('token', res.access_token);
    localStorage.setItem('nombre', res.nombre);
    localStorage.setItem('esAdmin', String(res.es_admin));
    this.token.set(res.access_token);
    this.nombre.set(res.nombre);
    this.esAdmin.set(res.es_admin);
  }

  private clear() {
    localStorage.removeItem('token');
    localStorage.removeItem('nombre');
    localStorage.removeItem('esAdmin');
    this.token.set(null);
    this.nombre.set(null);
    this.esAdmin.set(false);
  }
}
