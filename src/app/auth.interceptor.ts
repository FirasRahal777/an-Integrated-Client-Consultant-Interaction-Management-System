import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { environment } from '../environments/environment';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  // The token is only ever sent to our own API.
  if (!req.url.startsWith(`${environment.apiUrl}/`)) {
    return next(req);
  }

  const router = inject(Router);
  const token = sessionStorage.getItem('token');
  const request = token
    ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
    : req;

  return next(request).pipe(
    catchError((error: HttpErrorResponse) => {
      if (error.status === 401 && token) {
        sessionStorage.removeItem('token');
        localStorage.removeItem('user_email');
        router.navigate(['/']);
      }
      return throwError(() => error);
    })
  );
};
