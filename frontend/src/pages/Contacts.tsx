import { useState } from 'react';
import { useContacts } from '../api/hooks';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../api/client';
import type { Contact } from '../api/client';
import { Loader2, Plus, Mail, Trash2, Pencil, Check, X, Search } from 'lucide-react';

export function ContactsPage() {
  const { data, isLoading, error } = useContacts();
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [company, setCompany] = useState('');
  const [title, setTitle] = useState('');
  const [search, setSearch] = useState('');
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editForm, setEditForm] = useState({ name: '', email: '', company: '', title: '' });
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null);
  const [deletingIds, setDeletingIds] = useState<Set<number>>(new Set());
  const queryClient = useQueryClient();

  const createMutation = useMutation({
    mutationFn: () => api.createContact({ name, email, company, title }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contacts'] });
      setShowForm(false);
      setName(''); setEmail(''); setCompany(''); setTitle('');
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<Contact> }) => api.updateContact(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contacts'] });
      setEditingId(null);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => {
      setDeletingIds(prev => new Set(prev).add(id));
      return api.deleteContact(id);
    },
    onSettled: () => {
      setDeletingIds(prev => {
        const next = new Set(prev);
        confirmDeleteId !== null && next.delete(confirmDeleteId);
        return next;
      });
      setConfirmDeleteId(null);
      queryClient.invalidateQueries({ queryKey: ['contacts'] });
    },
  });

  const startEdit = (c: Contact) => {
    setEditingId(c.id);
    setEditForm({ name: c.name, email: c.email, company: c.company || '', title: c.title || '' });
  };

  const filteredContacts = data?.contacts.filter(c => {
    if (!search.trim()) return true;
    const q = search.toLowerCase();
    return (
      c.name.toLowerCase().includes(q) ||
      c.email.toLowerCase().includes(q) ||
      (c.company || '').toLowerCase().includes(q) ||
      (c.title || '').toLowerCase().includes(q)
    );
  }) || [];

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Contacts</h1>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700"
        >
          <Plus className="w-4 h-4" /> Add Contact
        </button>
      </div>

      {showForm && (
        <div className="bg-white rounded-xl p-6 shadow-sm border border-gray-100 mb-6">
          <div className="grid grid-cols-4 gap-4 mb-4">
            <input type="text" placeholder="Name" value={name}
              onChange={(e) => setName(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm" />
            <input type="email" placeholder="Email" value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm" />
            <input type="text" placeholder="Company" value={company}
              onChange={(e) => setCompany(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm" />
            <input type="text" placeholder="Title (optional)" value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-lg text-sm" />
          </div>
          <button onClick={() => createMutation.mutate()}
            disabled={createMutation.isPending || !name || !email}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm disabled:opacity-50">
            {createMutation.isPending ? 'Saving...' : 'Save Contact'}
          </button>
        </div>
      )}

      {/* Search */}
      <div className="mb-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search by name, email, company, or title..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm"
          />
        </div>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
        </div>
      ) : error ? (
        <div className="bg-red-50 rounded-xl p-6 text-center">
          <p className="text-red-600 text-sm">Failed to load contacts</p>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-100">
                <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Name</th>
                <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Email</th>
                <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Company</th>
                <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Title</th>
                <th className="text-left px-4 py-3 text-sm font-medium text-gray-500">Source</th>
                <th className="text-right px-4 py-3 text-sm font-medium text-gray-500">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredContacts.map((c) => (
                <tr key={c.id} className="border-b border-gray-50 hover:bg-gray-50">
                  {editingId === c.id ? (
                    <>
                      <td className="px-4 py-2">
                        <input type="text" value={editForm.name}
                          onChange={(e) => setEditForm(f => ({ ...f, name: e.target.value }))}
                          className="w-full px-2 py-1 border border-gray-300 rounded text-sm" />
                      </td>
                      <td className="px-4 py-2">
                        <input type="email" value={editForm.email}
                          onChange={(e) => setEditForm(f => ({ ...f, email: e.target.value }))}
                          className="w-full px-2 py-1 border border-gray-300 rounded text-sm" />
                      </td>
                      <td className="px-4 py-2">
                        <input type="text" value={editForm.company}
                          onChange={(e) => setEditForm(f => ({ ...f, company: e.target.value }))}
                          className="w-full px-2 py-1 border border-gray-300 rounded text-sm" />
                      </td>
                      <td className="px-4 py-2">
                        <input type="text" value={editForm.title}
                          onChange={(e) => setEditForm(f => ({ ...f, title: e.target.value }))}
                          className="w-full px-2 py-1 border border-gray-300 rounded text-sm" />
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-500">{c.source}</td>
                      <td className="px-4 py-3 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            onClick={() => updateMutation.mutate({ id: c.id, data: editForm })}
                            disabled={updateMutation.isPending}
                            className="text-green-600 hover:text-green-700 p-1"
                            title="Save"
                          >
                            <Check className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => setEditingId(null)}
                            className="text-gray-400 hover:text-gray-600 p-1"
                            title="Cancel"
                          >
                            <X className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </>
                  ) : (
                    <>
                      <td className="px-4 py-3 text-sm font-medium text-gray-900">{c.name}</td>
                      <td className="px-4 py-3 text-sm text-gray-600 flex items-center gap-2">
                        <Mail className="w-4 h-4 text-gray-400" />
                        {c.email}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-600">{c.company || '-'}</td>
                      <td className="px-4 py-3 text-sm text-gray-600">{c.title || '-'}</td>
                      <td className="px-4 py-3 text-sm text-gray-500">{c.source}</td>
                      <td className="px-4 py-3 text-right">
                        {confirmDeleteId === c.id ? (
                          <div className="flex items-center justify-end gap-2">
                            <span className="text-xs text-red-600">Delete {c.name}?</span>
                            <button
                              onClick={() => deleteMutation.mutate(c.id)}
                              disabled={deletingIds.has(c.id)}
                              className="text-xs px-2 py-1 bg-red-600 text-white rounded hover:bg-red-700"
                            >
                              {deletingIds.has(c.id) ? '...' : 'Yes'}
                            </button>
                            <button
                              onClick={() => setConfirmDeleteId(null)}
                              className="text-xs px-2 py-1 bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
                            >
                              No
                            </button>
                          </div>
                        ) : (
                          <div className="flex items-center justify-end gap-1">
                            <button
                              onClick={() => startEdit(c)}
                              className="text-gray-400 hover:text-blue-600 p-1"
                              title="Edit"
                            >
                              <Pencil className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => setConfirmDeleteId(c.id)}
                              disabled={deletingIds.has(c.id)}
                              className="text-red-400 hover:text-red-600 p-1"
                              title="Delete contact"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        )}
                      </td>
                    </>
                  )}
                </tr>
              ))}
              {!filteredContacts.length && (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">
                  {search ? 'No contacts match your search.' : 'No contacts yet. Add contacts to use with cold emails and follow-ups.'}
                </td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
