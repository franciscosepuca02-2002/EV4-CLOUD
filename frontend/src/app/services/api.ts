import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../environments/environment';

const API = environment.apiUrl;

export interface Producto {
  id: number;
  nombre: string;
  descripcion?: string | null;
  precio: number;
  stock: number;
}
export interface ItemCarrito {
  id: number;
  producto_id: number;
  nombre: string;
  precio: number;
  cantidad: number;
  subtotal: number;
}
export interface Orden {
  id: number;
  total: number;
  estado: string;
}
export interface Archivo {
  id: number;
  nombre: string;
  tamano_bytes: number;
  url?: string | null;
}
export interface Espacio {
  cuota_bytes: number;
  usado_bytes: number;
  disponible_bytes: number;
  archivos: Archivo[];
}
export interface PagoTarjeta {
  orden_id: number;
  numero_tarjeta: string;
  mes_vencimiento: number;
  anio_vencimiento: number;
  cvv: string;
  nombre_titular: string;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);

  // Productos
  productos() {
    return this.http.get<Producto[]>(`${API}/productos`);
  }

  // Carrito
  carrito() {
    return this.http.get<ItemCarrito[]>(`${API}/carrito`);
  }
  agregarCarrito(producto_id: number, cantidad = 1) {
    return this.http.post<ItemCarrito>(`${API}/carrito`, { producto_id, cantidad });
  }
  quitarCarrito(id: number) {
    return this.http.delete(`${API}/carrito/${id}`);
  }

  // Compras / pagos
  checkout() {
    return this.http.post<Orden>(`${API}/compras/checkout`, {});
  }
  misCompras() {
    return this.http.get<Orden[]>(`${API}/compras`);
  }
  pagarTarjeta(data: PagoTarjeta) {
    return this.http.post(`${API}/pagos/tarjeta`, data);
  }

  // Archivos
  archivos() {
    return this.http.get<Espacio>(`${API}/archivos`);
  }
  subirArchivo(file: File) {
    const fd = new FormData();
    fd.append('archivo', file);
    return this.http.post<Archivo>(`${API}/archivos`, fd);
  }
}
