import { Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService, Producto } from '../services/api';
import { AuthService } from '../services/auth';

@Component({
  selector: 'app-productos',
  template: `
    <h1>Catálogo de productos</h1>
    @if (mensaje()) {
      <div class="msg ok">{{ mensaje() }}</div>
    }
    @if (error()) {
      <div class="msg err">{{ error() }}</div>
    }
    @if (cargando()) {
      <p class="muted">Cargando productos…</p>
    } @else {
      <div class="grid">
        @for (p of productos(); track p.id) {
          <div class="card">
            <h2>{{ p.nombre }}</h2>
            <p class="muted">{{ p.descripcion }}</p>
            <p class="price">$ {{ p.precio }}</p>
            <p class="muted">Stock: {{ p.stock }}</p>
            <button class="btn btn-block" (click)="agregar(p)">Agregar al carrito</button>
          </div>
        } @empty {
          <p class="muted">No hay productos disponibles.</p>
        }
      </div>
    }
  `,
})
export class Productos {
  private api = inject(ApiService);
  private auth = inject(AuthService);
  private router = inject(Router);

  productos = signal<Producto[]>([]);
  cargando = signal(true);
  mensaje = signal('');
  error = signal('');

  constructor() {
    this.api.productos().subscribe({
      next: (list) => {
        this.productos.set(list);
        this.cargando.set(false);
      },
      error: () => {
        this.error.set('No se pudieron cargar los productos.');
        this.cargando.set(false);
      },
    });
  }

  agregar(p: Producto) {
    if (!this.auth.isLoggedIn()) {
      this.router.navigate(['/login']);
      return;
    }
    this.mensaje.set('');
    this.error.set('');
    this.api.agregarCarrito(p.id, 1).subscribe({
      next: () => this.mensaje.set(`"${p.nombre}" agregado al carrito.`),
      error: (e) => this.error.set(e?.error?.detail || 'No se pudo agregar al carrito.'),
    });
  }
}
