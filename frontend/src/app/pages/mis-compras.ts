import { Component, inject, signal } from '@angular/core';
import { ApiService, Orden } from '../services/api';

@Component({
  selector: 'app-mis-compras',
  template: `
    <h1>Mis compras</h1>
    @if (error()) {
      <div class="msg err">{{ error() }}</div>
    }
    @if (cargando()) {
      <p class="muted">Cargando…</p>
    } @else if (ordenes().length === 0) {
      <p class="muted">Todavía no tienes compras.</p>
    } @else {
      <table>
        <tr>
          <th># Orden</th>
          <th>Total</th>
          <th>Estado</th>
        </tr>
        @for (o of ordenes(); track o.id) {
          <tr>
            <td>{{ o.id }}</td>
            <td>$ {{ o.total }}</td>
            <td>{{ o.estado }}</td>
          </tr>
        }
      </table>
    }
  `,
})
export class MisCompras {
  private api = inject(ApiService);

  ordenes = signal<Orden[]>([]);
  cargando = signal(true);
  error = signal('');

  constructor() {
    this.api.misCompras().subscribe({
      next: (list) => {
        this.ordenes.set(list);
        this.cargando.set(false);
      },
      error: () => {
        this.error.set('No se pudieron cargar tus compras.');
        this.cargando.set(false);
      },
    });
  }
}
