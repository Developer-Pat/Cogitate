// "CREATE NEW COLLECTION" CREATES (ruled A): the button used to call onClose() and discard the
// typed name. It now creates with the entity's type, adds the entity, and refreshes the list.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'

const mocks = vi.hoisted(() => ({
  listCollections: vi.fn(),
  createCollection: vi.fn(),
  addItemToCollection: vi.fn(),
  addSuccess: vi.fn(),
  addError: vi.fn(),
}))

vi.mock('@/services/domain/CollectionsService', () => ({
  collectionsService: {
    listCollections: mocks.listCollections,
    createCollection: mocks.createCollection,
    addItemToCollection: mocks.addItemToCollection,
  },
}))

vi.mock('@/stores/notificationStore', () => ({
  useNotificationStore: {
    getState: () => ({ addSuccess: mocks.addSuccess, addError: mocks.addError }),
  },
}))

import { AddToCollectionModal } from '../AddToCollectionModal'

const createdCollection = {
  id: 'c-new',
  name: 'New Kit',
  description: null,
  entity_type: 'tool' as const,
  color: '#3B82F6',
  icon: 'folder',
  user_key: 'default',
  is_active: true,
  item_count: 1,
  items: [
    {
      id: 'i-1',
      collection_id: 'c-new',
      entity_id: 'tool-1',
      entity_type: 'tool' as const,
      entity_name: 'Brave Search',
      added_at: '2026-12-04T00:00:00Z',
    },
  ],
  created_at: '2026-12-04T00:00:00Z',
  updated_at: '2026-12-04T00:00:00Z',
}

const renderModal = () =>
  render(
    <AddToCollectionModal
      entityId="tool-1"
      entityName="Brave Search"
      entityType="tool"
      onClose={vi.fn()}
      onAdded={vi.fn()}
    />,
  )

const openCreateForm = async () => {
  fireEvent.click(await screen.findByRole('button', { name: 'Create your first collection' }))
  fireEvent.change(screen.getByPlaceholderText('Enter collection name'), {
    target: { value: 'New Kit' },
  })
}

describe('the Add to Collection modal — Create new collection', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mocks.listCollections.mockResolvedValue({ collections: [], total: 0 })
    mocks.createCollection.mockResolvedValue(createdCollection)
    mocks.addItemToCollection.mockResolvedValue(createdCollection.items[0])
  })

  it("creates with the entity's type, adds the entity, and refreshes the list", async () => {
    mocks.listCollections
      .mockResolvedValueOnce({ collections: [], total: 0 })
      .mockResolvedValue({ collections: [createdCollection], total: 1 })

    renderModal()
    await openCreateForm()
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    await waitFor(() => {
      expect(mocks.createCollection).toHaveBeenCalledWith({ name: 'New Kit', entity_type: 'tool' })
    })
    expect(mocks.addItemToCollection).toHaveBeenCalledWith('c-new', {
      entity_id: 'tool-1',
      entity_type: 'tool',
      entity_name: 'Brave Search',
    })
    expect(mocks.addSuccess).toHaveBeenCalledWith(
      'Collection Created',
      '"New Kit" created and "Brave Search" added to it',
    )
    // The list is the source of truth: refetched, and the new row shows as already holding the entity.
    expect(mocks.listCollections).toHaveBeenCalledTimes(2)
    expect(await screen.findByText('Already in these collections:')).toBeInTheDocument()
  })

  it('keeps Create disabled until the name has something in it', async () => {
    renderModal()
    fireEvent.click(
      await screen.findByRole('button', { name: 'Create your first collection' }),
    )

    expect(screen.getByRole('button', { name: 'Create' })).toBeDisabled()
    fireEvent.change(screen.getByPlaceholderText('Enter collection name'), {
      target: { value: '   ' },
    })
    expect(screen.getByRole('button', { name: 'Create' })).toBeDisabled()
  })

  it("passes the server's sentence through when the create fails", async () => {
    mocks.createCollection.mockRejectedValue(new Error('Failed to create collection: name too long'))

    renderModal()
    await openCreateForm()
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    await waitFor(() => {
      expect(mocks.addError).toHaveBeenCalledWith(
        'Failed to Create',
        'Failed to create collection: name too long',
      )
    })
    expect(mocks.addItemToCollection).not.toHaveBeenCalled()
    // The form stays open — the typed name is not discarded.
    expect(screen.getByPlaceholderText('Enter collection name')).toHaveValue('New Kit')
  })

  it('says "created, not added" when the add fails after the create', async () => {
    mocks.addItemToCollection.mockRejectedValue(new Error('500'))

    renderModal()
    await openCreateForm()
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    await waitFor(() => {
      expect(mocks.addError).toHaveBeenCalledWith(
        'Created, Not Added',
        '"New Kit" was created, but "Brave Search" was not added to it.',
      )
    })
    expect(mocks.addSuccess).not.toHaveBeenCalled()
    // The collection exists, so the list is refreshed even on this path.
    expect(mocks.listCollections).toHaveBeenCalledTimes(2)
  })
})
