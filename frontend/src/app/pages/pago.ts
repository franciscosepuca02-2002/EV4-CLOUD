import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { ApiService } from '../services/api';

@Component({
  selector: 'app-pago',
  imports: [FormsModule, RouterLink],
  template: `
    <div class="card form">
      <h1>Pago con tarjeta</h1>
      <p class="muted">Orden #{{ ordenId }}</p>
      @if (error()) {
        <div class="msg err">{{ error() }}</div>
      }
      @if (ok()) {
        <div class="msg ok">{{ ok() }}</div>
        <div class="actions">
          <a class="btn" routerLink="/mis-compras">Ver mis compras</a>
        </div>
      } @else {
        <label>Nombre del titular</label>
        <input [(ngModel)]="nombre_titular" />
        <label>Número de tarjeta</label>
        <input [(ngModel)]="numero_tarjeta" maxlength="16" placeholder="4111111111111111" />
        <label>Mes venc.</label>
        <input type="number" [(ngModel)]="mes_vencimiento" min="1" max="12" placeholder="12" />
        <label>Año venc.</label>
        <input type="number" [(ngModel)]="anio_vencimiento" placeholder="2027" />
        <label>CVV</label>
        <input [(ngModel)]="cvv" maxlength="4" placeholder="123" />
        <div class="actions">
          <button class="btn btn-block" (click)="pagar()" [disabled]="procesando()">
            {{ procesando() ? 'Procesando pago…' : 'Pagar' }}
          </button>
        </div>
      }
    </div>
  `,
})
export class Pago {
  private api = inject(ApiService);
  private route = inject(ActivatedRoute);

  ordenId = Number(this.route.snapshot.paramMap.get('ordenId'));
  nombre_titular = '';
  numero_tarjeta = '';
  mes_vencimiento: number | null = null;
  anio_vencimiento: number | null = null;
  cvv = '';
  error = signal('');
  ok = signal('');
  procesando = signal(false);

  pagar() {
    this.error.set('');
    this.procesando.set(true);
    this.api
      .pagarTarjeta({
        orden_id: this.ordenId,
        numero_tarjeta: this.numero_tarjeta,
        mes_vencimiento: Number(this.mes_vencimiento),
        anio_vencimiento: Number(this.anio_vencimiento),
        cvv: this.cvv,
        nombre_titular: this.nombre_titular,
      })
      .subscribe({
        next: () => {
          this.ok.set('¡Pago procesado correctamente! Revisa tu correo con el detalle.');
          this.procesando.set(false);
        },
        error: (e) => {
          this.error.set(e?.error?.detail || 'No se pudo procesar el pago.');
          this.procesando.set(false);
        },
      });
  }
}
