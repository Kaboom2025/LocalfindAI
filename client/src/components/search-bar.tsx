import { useState } from 'react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Search, Loader2 } from 'lucide-react';

interface SearchBarProps {
  onSearch: (query: string) => void;
  loading?: boolean;
  placeholder?: string;
}

export function SearchBar({ onSearch, loading = false, placeholder = "Try: bakeries that sell gluten free near me" }: SearchBarProps) {
  const [query, setQuery] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim() && !loading) {
      onSearch(query.trim());
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSubmit(e);
    }
  };

  return (
    <div className="bg-white shadow-sm relative z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        <div className="max-w-2xl mx-auto">
          <form onSubmit={handleSubmit} className="relative">
            <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
              <Search className="h-5 w-5 text-gray-400" />
            </div>
            <Input
              type="text"
              placeholder={placeholder}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              className="w-full pl-12 pr-12 py-4 text-lg border border-gray-300 rounded-full shadow-sm focus:ring-2 focus:ring-google-blue focus:border-transparent transition-all duration-200"
              disabled={loading}
              data-testid="input-search"
            />
            <div className="absolute inset-y-0 right-0 pr-4 flex items-center">
              <Button
                type="submit"
                disabled={loading || !query.trim()}
                className="bg-google-blue hover:bg-blue-600 text-white p-2 rounded-full transition-colors duration-200"
                data-testid="button-search"
              >
                {loading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Search className="h-4 w-4" />
                )}
              </Button>
            </div>
          </form>
          <div className="mt-2 text-sm text-gray-600 text-center">
            Powered by AI for natural language business discovery
          </div>
        </div>
      </div>
    </div>
  );
}
