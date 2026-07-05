import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../services/auth';

@Component({
  selector: 'app-registro',
  imports: [FormsModule, RouterLink],
  template: `
    <div class="card form">
      <h1>Crear cuenta</h1>
      @if (error()) {
        <div class="msg err">{{ error() }}</div>
      }
      <label>Nombre</label>
      <input [(ngModel)]="nombre" />
      <label>Correo</label>
      <input type="email" [(ngModel)]="email" placeholder="tucorreo@ejemplo.com" />
      <label>Teléfono (para notificaciones, formato +569...)</label>
      <input [(ngModel)]="telefono" placeholder="+56912345678" />
      <label>Contraseña</label>
      <input type="password" [(ngModel)]="password" />
      <div class="actions">
        <button class="btn btn-block" (click)="registrar()" [disabled]="cargando()">
          {{ cargando() ? 'Creando…' : 'Registrarme' }}
        </button>
      </div>
      <p class="muted">¿Ya tienes cuenta? <a routerLink="/login">Ingresa</a></p>
    </div>
  `,
})
export class Registro {
  private auth = inject(AuthService);
  private router = inject(Router);

  nombre = '';
  email = '';
  telefono = '';
  password = '';
  error = signal('');
  cargando = signal(false);

  registrar() {
    this.error.set('');
    this.cargando.set(true);
    this.auth
      .registro({
        nombre: this.nombre,
        email: this.email,
        telefono: this.telefono || undefined,
        password: this.password,
      })
      .subscribe({
        next: () =>
          this.router.navigate(['/validar'], { queryParams: { email: this.email } }),
        error: (e) => {
          this.error.set(e?.error?.detail || 'No se pudo registrar');
          this.cargando.set(false);
        },
      });
  }
}
