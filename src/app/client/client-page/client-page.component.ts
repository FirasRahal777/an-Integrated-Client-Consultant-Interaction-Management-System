import { Component, OnInit } from '@angular/core';  // <-- import OnInit
import { Router, RouterModule, RouterOutlet } from '@angular/router';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-client-page',
  standalone: true,
  imports: [CommonModule, RouterModule, RouterOutlet, FormsModule],
  templateUrl: './client-page.component.html',
  styleUrls: ['./client-page.component.css']
})
export class ClientPageComponent implements OnInit {  // <-- implement OnInit
  rightSidebarOpen = false;
  responses: any[] = [];
  responseCount = 0; 

  userEmail: string = localStorage.getItem('user_email') || '';

  constructor(private router: Router, private http: HttpClient) {}

  ngOnInit(): void {
    this.fetchResponsesForUser();  // <-- fetch immediately on load
  }

  isZonesRoute(): boolean {
    return this.router.url.includes('/zones');
  }

  toggleRightSidebar(): void {
    this.rightSidebarOpen = !this.rightSidebarOpen;

    if (this.rightSidebarOpen) {
      this.fetchResponsesForUser();  // optional: refresh on toggle open
    }
  }

  openSidebar(): void {
    this.router.navigate([{ outlets: { sidebar: ['sidebar'] } }], { relativeTo: this.router.routerState.root });
  }

  fetchResponsesForUser(): void {
    this.http.get<any[]>(`${environment.apiUrl}/responses/by_user?email=${this.userEmail}`).subscribe({
      next: (res) => {
        this.responses = res;
        this.responseCount = res.length;
      },
      error: (err) => {
        console.error('Failed to fetch responses for user:', err);
      }
    });
  }
  deleteAllResponses(): void {
  if (!confirm("Are you sure you want to delete all responses?")) return;

  this.http.delete<{ deleted_count: number }>(
    `${environment.apiUrl}/responses/by_user?email=${this.userEmail}`
  ).subscribe({
    next: (res) => {
      this.responses = [];
      this.responseCount = 0;
    },
    error: (err) => {
      console.error('Failed to delete responses:', err);
    }
  });
}

}
