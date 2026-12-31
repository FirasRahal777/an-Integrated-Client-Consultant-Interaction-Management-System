import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule, RouterOutlet } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-client-page',
  standalone: true,
  imports: [CommonModule, RouterModule, RouterOutlet, FormsModule],
  templateUrl: './cons-page.component.html',
  styleUrls: ['./cons-page.component.css']
})
export class ConsPageComponent implements OnInit {
  rightSidebarOpen = false;
  unresolvedCount = 0;

  // Form input values
  ticketId = '';
  answer = '';
  link = '';

  // Responses from backend
  responses: any[] = [];

  constructor(private http: HttpClient) {}

ngOnInit(): void {
  this.fetchUnresolvedCount();
  this.loadResponses(); // 🔥 Load all responses

  setInterval(() => {
    this.fetchUnresolvedCount();
  }, 10000);
}


  fetchUnresolvedCount(): void {
    this.http.get<{ unresolved_count: number }>(
      `${environment.apiUrl}/tickets/unresolved_count`
    ).subscribe({
      next: (res) => {
        this.unresolvedCount = res.unresolved_count;
      },
      error: (err) => {
        console.error('Failed to fetch unresolved ticket count:', err);
      }
    });
  }

  toggleRightSidebar(): void {
    this.rightSidebarOpen = !this.rightSidebarOpen;
  }

  submitResponse(): void {
    if (!this.ticketId || !this.answer) {
      alert('Ticket ID and Answer are required.');
      return;
    }

    const payload = {
      device_id: this.ticketId.toUpperCase(),
      message: this.answer,
      youtube_link: this.link,
      consultant_email: 'consultant@example.com'
    };

    this.http.post(`${environment.apiUrl}/responses`, payload).subscribe({
      next: () => {
        this.loadResponses(this.ticketId);
        this.ticketId = '';
        this.answer = '';
        this.link = '';
      },
      error: (err) => {
        console.error('Error submitting response:', err);
      }
    });
  }

loadResponses(deviceId?: string): void {
  const url = deviceId
    ? `${environment.apiUrl}/responses/${deviceId.toUpperCase()}`
    : `${environment.apiUrl}/responses`; // all responses

  this.http.get<any[]>(url).subscribe({
    next: (res) => {
      this.responses = res;
    },
    error: (err) => {
      console.error('Error loading responses:', err);
    }
  });
}

}
