import { Component, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService, ItemCarrito } from '../services/api';

@Component({
  selector: 'app-carrito',
  template: `
    <h1>Mi carrito</h1>
    @if (error()) {
      <div class="msg err">{{ error() }}</div>
    }
    @if (cargando()) {
      <p class="muted">Cargando…</p>
    } @else if (items().length === 0) {
      <p class="muted">Tu carrito está vacío.</p>
    } @else {
      <table>
        <tr>
          <th>Producto</th>
          <th>Precio</th>
          <th>Cantidad</th>
          <th>Subtotal</th>
          <th></th>
        </tr>
        @for (it of items(); track it.id) {
          <tr>
            <td>{{ it.nombre }}</td>
            <td>$ {{ it.precio }}</td>
            <td>{{ it.cantidad }}</td>
            <td>$ {{ it.subtotal }}</td>
            <td>
              <button class="btn btn-danger" (click)="quitar(it)">Quitar</button>
            </td>
          </tr>
        }
      </table>
      <div class="actions">
        <span class="price">Total: $ {{ total() }}</span>
        <button class="btn" (click)="pagar()" [disabled]="procesando()">
          {{ procesando() ? 'Procesando…' : 'Finalizar compra' }}
        </button>
      </div>
    }
  `,
})
export class Carrito {
  private api = inject(ApiService);
  private router = inject(Router);

  items = signal<ItemCarrito[]>([]);
  cargando = signal(true);
  procesando = signal(false);
  error = signal('');
  total = computed(() => this.items().reduce((s, it) => s + it.subtotal, 0));

  constructor() {
    this.cargar();
  }

  cargar() {
    this.api.carrito().subscribe({
      next: (list) => {
        this.items.set(list);
        this.cargando.set(false);
      },
      error: () => {
        this.error.set('No se pudo cargar el carrito.');
        this.cargando.set(false);
      },
    });
  }

  quitar(it: ItemCarrito) {
    this.api.quitarCarrito(it.id).subscribe({
      next: () => this.items.set(this.items().filter((x) => x.id !== it.id)),
      error: () => this.error.set('No se pudo quitar el producto.'),
    });
  }

  pagar() {
    this.error.set('');
    this.procesando.set(true);
    this.api.checkout().subscribe({
      next: (orden) => this.router.navigate(['/pago', orden.id]),
      error: (e) => {
        this.error.set(e?.error?.detail || 'No se pudo crear la orden.');
        this.procesando.set(false);
      },
    });
  }
}
