import { HttpInterceptorFn } from '@angular/common/http';

/** Agrega el header Authorization: Bearer <token> a cada petición si hay sesión. */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const token = localStorage.getItem('token');
  if (token) {
    req = req.clone({ setHeaders: { Authorization: `Bearer ${token}` } });
  }
  return next(req);
};
