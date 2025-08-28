import { useMutation } from '@tanstack/react-query';
import { apiRequest } from '@/lib/queryClient';
import type { SearchRequest, SearchResponse } from '@shared/schema';

export function useSearch() {
  return useMutation({
    mutationFn: async (searchData: SearchRequest): Promise<SearchResponse> => {
      const response = await apiRequest('POST', '/api/search', searchData);
      return response.json();
    },
  });
}

export function useReverseGeocode() {
  return useMutation({
    mutationFn: async (coords: { latitude: number; longitude: number }) => {
      const response = await apiRequest('POST', '/api/geocode/reverse', coords);
      return response.json();
    },
  });
}
