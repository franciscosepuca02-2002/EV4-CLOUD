import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { AuthService } from '../services/auth';

@Component({
  selector: 'app-validar',
  imports: [FormsModule],
  template: `
    <div class="card form">
      <h1>Validar cuenta</h1>
      <p class="muted">Te enviamos un código de 6 dígitos a tu correo. Ingrésalo para activar tu cuenta.</p>
      @if (error()) {
        <div class="msg err">{{ error() }}</div>
      }
      @if (ok()) {
        <div class="msg ok">{{ ok() }}</div>
      }
      <label>Correo</label>
      <input type="email" [(ngModel)]="email" />
      <label>Código</label>
      <input [(ngModel)]="codigo" maxlength="6" placeholder="000000" />
      <div class="actions">
        <button class="btn btn-block" (click)="validar()" [disabled]="cargando()">
          {{ cargando() ? 'Validando…' : 'Validar' }}
        </button>
      </div>
    </div>
  `,
})
export class Validar {
  private auth = inject(AuthService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);

  email = this.route.snapshot.queryParamMap.get('email') || '';
  codigo = '';
  error = signal('');
  ok = signal('');
  cargando = signal(false);

  validar() {
    this.error.set('');
    this.ok.set('');
    this.cargando.set(true);
    this.auth.validar(this.email, this.codigo).subscribe({
      next: () => {
        this.ok.set('¡Cuenta activada! Redirigiendo al inicio de sesión…');
        setTimeout(() => this.router.navigate(['/login']), 1500);
      },
      error: (e) => {
        this.error.set(e?.error?.detail || 'No se pudo validar la cuenta');
        this.cargando.set(false);
      },
    });
  }
}
