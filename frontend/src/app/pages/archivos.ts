import { Component, inject, signal } from '@angular/core';
import { ApiService, Espacio } from '../services/api';

@Component({
  selector: 'app-archivos',
  template: `
    <h1>Mis archivos</h1>
    @if (error()) {
      <div class="msg err">{{ error() }}</div>
    }
    @if (ok()) {
      <div class="msg ok">{{ ok() }}</div>
    }

    <div class="card">
      <h2>Subir archivo</h2>
      <input type="file" (change)="seleccionar($event)" />
      <div class="actions">
        <button class="btn" (click)="subir()" [disabled]="!archivo || subiendo()">
          {{ subiendo() ? 'Subiendo…' : 'Subir a S3' }}
        </button>
      </div>
    </div>

    @if (espacio(); as e) {
      <div class="card" style="margin-top:1rem">
        <h2>Espacio usado</h2>
        <div class="bar"><span [style.width.%]="porcentaje(e)"></span></div>
        <p class="muted">
          {{ mb(e.usado_bytes) }} MB usados de {{ mb(e.cuota_bytes) }} MB ·
          disponible {{ mb(e.disponible_bytes) }} MB
        </p>

        <h2>Archivos</h2>
        @if (e.archivos.length === 0) {
          <p class="muted">Aún no has subido archivos.</p>
        } @else {
          <table>
            <tr>
              <th>Nombre</th>
              <th>Tamaño</th>
              <th>Descargar</th>
            </tr>
            @for (a of e.archivos; track a.id) {
              <tr>
                <td>{{ a.nombre }}</td>
                <td>{{ mb(a.tamano_bytes) }} MB</td>
                <td>
                  @if (a.url) {
                    <a class="btn" [href]="a.url" target="_blank" rel="noopener">Descargar</a>
                  }
                </td>
              </tr>
            }
          </table>
        }
      </div>
    }
  `,
})
export class Archivos {
  private api = inject(ApiService);

  archivo: File | null = null;
  espacio = signal<Espacio | null>(null);
  error = signal('');
  ok = signal('');
  subiendo = signal(false);

  constructor() {
    this.cargar();
  }

  cargar() {
    this.api.archivos().subscribe({
      next: (e) => this.espacio.set(e),
      error: () => this.error.set('No se pudo cargar el espacio.'),
    });
  }

  seleccionar(ev: Event) {
    const input = ev.target as HTMLInputElement;
    this.archivo = input.files?.[0] ?? null;
  }

  subir() {
    if (!this.archivo) return;
    this.error.set('');
    this.ok.set('');
    this.subiendo.set(true);
    this.api.subirArchivo(this.archivo).subscribe({
      next: (a) => {
        this.ok.set(`"${a.nombre}" subido. Te notificamos por WhatsApp/SMS.`);
        this.subiendo.set(false);
        this.archivo = null;
        this.cargar();
      },
      error: (e) => {
        this.error.set(e?.error?.detail || 'No se pudo subir el archivo.');
        this.subiendo.set(false);
      },
    });
  }

  mb(bytes: number): string {
    return (bytes / 1_048_576).toFixed(2);
  }

  porcentaje(e: Espacio): number {
    return e.cuota_bytes ? Math.min(100, (e.usado_bytes / e.cuota_bytes) * 100) : 0;
  }
}
