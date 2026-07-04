import { useQuery } from '@tanstack/react-query';
import { api } from '../api/client';

export function useStats() {
  return useQuery({ queryKey: ['stats'], queryFn: api.stats, refetchInterval: 30000 });
}

export function useJobs(minFit?: number) {
  return useQuery({ queryKey: ['jobs', minFit], queryFn: () => api.jobs({ min_fit: minFit }) });
}

export function useContacts() {
  return useQuery({ queryKey: ['contacts'], queryFn: api.contacts });
}

export function useApplications(status?: string) {
  return useQuery({ queryKey: ['applications', status], queryFn: () => api.applications(status) });
}
