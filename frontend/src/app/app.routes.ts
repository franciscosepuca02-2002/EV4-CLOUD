import { Routes } from '@angular/router';
import { authGuard } from './auth-guard';

export const routes: Routes = [
  { path: '', loadComponent: () => import('./pages/productos').then((m) => m.Productos) },
  { path: 'login', loadComponent: () => import('./pages/login').then((m) => m.Login) },
  { path: 'registro', loadComponent: () => import('./pages/registro').then((m) => m.Registro) },
  { path: 'validar', loadComponent: () => import('./pages/validar').then((m) => m.Validar) },
  {
    path: 'carrito',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/carrito').then((m) => m.Carrito),
  },
  {
    path: 'pago/:ordenId',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/pago').then((m) => m.Pago),
  },
  {
    path: 'archivos',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/archivos').then((m) => m.Archivos),
  },
  {
    path: 'mis-compras',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/mis-compras').then((m) => m.MisCompras),
  },
  { path: '**', redirectTo: '' },
];
