// auth.service.ts
import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { lastValueFrom } from 'rxjs';
import { tap } from 'rxjs/operators';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class AuthService {
  constructor(private http: HttpClient) {}

login(email: string, password: string) {
  const login$ = this.http.post<any>(`${environment.apiUrl}/login`, { email, password });
  return lastValueFrom(login$.pipe(
    tap((res) => {
      sessionStorage.setItem('token', res.token);
      localStorage.setItem('user_email', email);
    })
  ));
}

}
