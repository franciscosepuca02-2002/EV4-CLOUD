import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../services/auth';

@Component({
  selector: 'app-login',
  imports: [FormsModule, RouterLink],
  template: `
    <div class="card form">
      <h1>Ingresar</h1>
      @if (error()) {
        <div class="msg err">{{ error() }}</div>
      }
      <label>Correo</label>
      <input type="email" [(ngModel)]="email" placeholder="tucorreo@ejemplo.com" />
      <label>Contraseña</label>
      <input type="password" [(ngModel)]="password" (keyup.enter)="entrar()" />
      <div class="actions">
        <button class="btn btn-block" (click)="entrar()" [disabled]="cargando()">
          {{ cargando() ? 'Ingresando…' : 'Ingresar' }}
        </button>
      </div>
      <p class="muted">¿No tienes cuenta? <a routerLink="/registro">Regístrate</a></p>
    </div>
  `,
})
export class Login {
  private auth = inject(AuthService);
  private router = inject(Router);

  email = '';
  password = '';
  error = signal('');
  cargando = signal(false);

  entrar() {
    this.error.set('');
    this.cargando.set(true);
    this.auth.login(this.email, this.password).subscribe({
      next: () => this.router.navigate(['/']),
      error: (e) => {
        this.error.set(e?.error?.detail || 'No se pudo iniciar sesión');
        this.cargando.set(false);
      },
    });
  }
}
