// auth.service.ts
import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { lastValueFrom } from 'rxjs';
import { tap } from 'rxjs/operators';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class Cons_AuthService {
  constructor(private http: HttpClient) {}

cons_login(email: string, password: string) {
  const login$ = this.http.post<any>(`${environment.apiUrl}/cons_login`, { email, password });
  return lastValueFrom(login$.pipe(
    tap((res) => {
      sessionStorage.setItem('token', res.token);
      localStorage.setItem('user_email', email);
    })
  ));
}


}
