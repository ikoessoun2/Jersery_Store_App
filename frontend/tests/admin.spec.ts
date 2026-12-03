import { expect, test, type Page } from '@playwright/test'

const admin = {
  id: 1, first_name: 'Alex', last_name: 'Morgan', email: 'operator@example.test',
  role: 'ADMINISTRATOR', is_active: true, email_is_verified: true,
}

const overview = {
  categories: 3, sizes: 5, products: 12, variants: 34, customers: 8, orders: 5, paid_orders: 3,
  available_units: 75, low_stock_variants: 4, out_of_stock_variants: 2,
  simulated_revenue: [{ currency: 'GBP', amount: '350.00' }],
  order_activity: [
    { date: '2026-11-30', orders: 2, paid: 1 },
    { date: '2026-12-01', orders: 3, paid: 2 },
  ],
  recent_orders: [{ id: 'ord-1', customer_email: 'buyer@example.test', state: 'paid',
    total: '120.00', currency: 'GBP', created_at: '2026-12-01T10:00:00Z' }],
}

const empty = { count: 0, next: null, previous: null, results: [] }

test.beforeEach(async ({ page }) => {
  await page.route('**/api/communication/notifications/unread/', (route) => route.fulfill({ json: { count: 0 } }))
  await page.routeWebSocket('**/ws/communication/', () => { /* Keep this browser suite independent of Django. */ })
})

test('updates the notification bell on a server push', async ({ page }) => {
  await mockSession(page)
  let unread = 0
  let push: (() => void) | undefined
  await page.route('**/api/communication/notifications/unread/', (route) => route.fulfill({ json: { count: unread } }))
  await page.routeWebSocket('**/ws/communication/', (socket) => {
    push = () => socket.send(JSON.stringify({ type: 'notifications.changed' }))
  })
  await page.goto('/')
  await expect(page.getByRole('link', { name: 'Notifications', exact: true })).toBeVisible()
  await expect.poll(() => Boolean(push)).toBe(true)
  unread = 2
  push?.()
  await expect(page.getByRole('link', { name: 'Notifications, 2 unread' })).toBeVisible()
})

test('opens a support notification and replies from the conversation', async ({ page }) => {
  await mockSession(page)
  const root = '**/api/communication/'
  const thread = { id: 'support-thread', title: 'Morgan Buyer', kind: 'support' }
  const notification = {
    id: 'notice', kind: 'message.received', title: 'Message from Morgan Buyer',
    data: { conversation_id: thread.id }, read_at: null, created_at: '2026-12-03T10:00:00Z',
  }
  await page.route(root + 'notifications/unread/', (route) => route.fulfill({ json: { count: 1 } }))
  await page.route(root + 'notifications/?*', (route) => route.fulfill({
    json: { ...empty, count: 1, results: [notification] },
  }))
  await page.route(root + 'notifications/notice/read/', (route) => route.fulfill({ json: notification }))
  await page.route(root + 'conversations/?*', (route) => route.fulfill({
    json: { ...empty, count: 1, results: [thread] },
  }))
  await page.route(root + 'conversations/support-thread/', (route) => route.fulfill({ json: thread }))
  await page.route(root + 'conversations/support-thread/messages/**', async (route) => {
    if (route.request().method() === 'POST') {
      expect(route.request().postDataJSON()).toMatchObject({ body: 'Yes, it is in stock.' })
      await route.fulfill({ status: 201, json: {} })
    } else {
      await route.fulfill({ json: empty })
    }
  })
  await page.goto('/')
  await page.getByRole('link', { name: /Notifications/ }).click()
  await page.getByRole('button', { name: 'Open conversation' }).click()
  await expect(page.getByRole('heading', { name: thread.title })).toBeVisible()
  await page.getByLabel('Your message').fill('Yes, it is in stock.')
  const sent = page.waitForResponse((response) => response.request().method() === 'POST' && response.status() === 201)
  await page.getByRole('button', { name: 'Send message' }).click()
  await sent
  await expect(page.getByLabel('Your message')).toBeEmpty()
})

test('starts a private chat by selecting a colleague by name', async ({ page }) => {
  await mockSession(page)
  const root = '**/api/communication/'
  const thread = { id: 'direct-thread', title: 'Sam Admin', kind: 'direct' }
  await page.route(root + 'conversations/?*', (route) => route.fulfill({ json: empty }))
  await page.route(root + 'colleagues/?*', (route) => {
    const name = new URL(route.request().url()).searchParams.get('search')
    return route.fulfill({ json: name === 'Sam'
      ? { ...empty, count: 1, results: [{ id: 24, name: 'Sam Admin' }] }
      : empty })
  })
  await page.route(root + 'direct/', async (route) => {
    expect(route.request().postDataJSON()).toEqual({ recipient: 24 })
    await route.fulfill({ status: 201, json: thread })
  })
  await page.route(root + 'conversations/direct-thread/', (route) => route.fulfill({ json: thread }))
  await page.route(root + 'conversations/direct-thread/messages/**', (route) => route.fulfill({ json: empty }))
  await page.goto('/#/messages')
  await page.getByRole('button', { name: 'New private chat' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('searchbox', { name: 'Find a colleague' }).fill('Sam')
  await dialog.getByRole('button', { name: 'Sam Admin' }).click()
  await expect(page.getByRole('heading', { name: 'Sam Admin' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Private chats' })).toHaveAttribute('aria-pressed', 'true')
})

async function mockSession(page: Page, initiallySignedIn = true) {
  let signedIn = initiallySignedIn
  await page.route('**/api/csrf/', (route) => route.fulfill({ json: { csrf_token: 'test-csrf-token' } }))
  await page.route('**/api/users/me/', (route) => route.fulfill(signedIn
    ? { json: admin }
    : { status: 401, json: { detail: 'Authentication required.' } }))
  await page.route('**/token/refresh/', (route) => route.fulfill({ status: 401, json: {} }))
  await page.route('**/login/', async (route) => {
    expect(route.request().postDataJSON().email).toBe(admin.email)
    expect(route.request().headers()['x-csrftoken']).toBeTruthy()
    signedIn = true
    await route.fulfill({ json: { detail: 'Login successful.' } })
  })
  await page.route('**/token/logout/', async (route) => {
    signedIn = false
    await route.fulfill({ json: { detail: 'Logout successful.' } })
  })
  await page.route('**/api/admin/dashboard/', (route) => route.fulfill({ json: overview }))
}

test('signs in, renders backend KPIs, and signs out', async ({ page }) => {
  await mockSession(page, false)
  await page.goto('/')
  await page.getByLabel('Email address').fill(admin.email)
  await page.getByLabel('Password', { exact: true }).fill('dashboard-only-fixture')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'Overview' })).toBeVisible()
  await expect(page.getByText('Simulated revenue')).toBeVisible()
  await expect(page.getByText('£350.00', { exact: true })).toBeVisible()
  await expect(page.getByText('buyer@example.test')).toBeVisible()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByRole('button', { name: 'Sign in' })).toBeVisible()
})

test('returns to sign-in when refresh is rejected on an open workspace', async ({ page }) => {
  await mockSession(page)
  await page.route('**/api/categories/**', (route) => route.fulfill({ status: 401, json: {} }))
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Overview' })).toBeVisible()

  const refresh = page.waitForRequest('**/token/refresh/')
  await page.getByRole('link', { name: 'Catalog', exact: true }).click()
  expect((await refresh).headers()['x-csrftoken']).toBe('test-csrf-token')
  await expect(page.getByRole('button', { name: 'Sign in' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Sign out' })).toHaveCount(0)
})

test('searches and paginates categories, and creates a category', async ({ page }) => {
  await mockSession(page)
  let created = false
  await page.route('**/api/categories/**', async (route) => {
    const req = route.request()
    const params = new URL(req.url()).searchParams
    if (req.method() === 'POST') {
      expect(req.postDataJSON()).toEqual({ name: 'Away kits', description: 'New collection' })
      created = true
      await route.fulfill({ status: 201, json: { id: 3, ...req.postDataJSON() } })
      return
    }
    const second = params.get('page') === '2'
    const search = params.get('search')
    await route.fulfill({ json: {
      ...empty, count: search ? 1 : 21,
      next: !search && !second ? '/api/categories/?page=2' : null,
      previous: second ? '/api/categories/?page=1' : null,
      results: [{ id: second ? 2 : 1, name: second ? 'Training gear' : 'Home kits', description: 'Published' },
        ...(created ? [{ id: 3, name: 'Away kits', description: 'New collection' }] : [])],
    } })
  })
  await page.goto('/#/catalog')
  await expect(page.getByRole('cell', { name: 'Home kits', exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Next page' }).click()
  await expect(page.getByRole('cell', { name: 'Training gear', exact: true })).toBeVisible()
  const request = page.waitForRequest((req) => new URL(req.url()).searchParams.get('search') === 'home')
  await page.getByRole('searchbox').fill('home')
  await page.getByRole('button', { name: 'Search', exact: true }).click()
  expect(new URL((await request).url()).searchParams.get('page')).toBe('1')
  await page.getByRole('button', { name: 'New category' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Name', { exact: true }).fill('Away kits')
  await dialog.getByLabel('Description').fill('New collection')
  await dialog.getByRole('button', { name: 'Save' }).click()
  await expect(dialog).toBeHidden()
  await expect(page.getByText('Category created.', { exact: true })).toBeVisible()
})

test('uploads a product photo from the catalog gallery without entering an ID', async ({ page }) => {
  await mockSession(page)
  await page.route('**/api/products/?*', (route) => route.fulfill({ json: {
    ...empty, count: 1, results: [{ id: 8, name: 'Training jersey', category_name: 'Kits' }],
  } }))
  await page.route('**/api/product-images/?*', (route) => route.fulfill({ json: empty }))
  await page.route('**/api/product-images/', async (route) => {
    expect(route.request().headers()['content-type']).toContain('multipart/form-data; boundary=')
    expect(route.request().headers()['x-csrftoken']).toBeTruthy()
    expect(route.request().postData()).toContain('Training jersey front')
    await route.fulfill({ status: 201, json: { id: 4 } })
  })
  await page.goto('/#/catalog?collection=products')
  await page.getByRole('button', { name: 'Photos for Training jersey' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Image file').setInputFiles({
    name: 'front.png', mimeType: 'image/png', buffer: Buffer.from('image fixture'),
  })
  await dialog.getByLabel('Image description').fill('Training jersey front')
  await dialog.getByRole('button', { name: 'Upload photo' }).click()
  await expect(dialog.getByText('Photo uploaded.')).toBeVisible()
})

test('retries an uncertain stock movement with the same key', async ({ page }) => {
  await mockSession(page)
  await page.route('**/api/admin/inventory/**', (route) => route.fulfill({ json: {
    ...empty, count: 1, results: [{ variant_id: 4, sku: 'HOME-M', product: 'Home shirt',
      size: 'Medium', quantity: 7, reserved: 2, available: 5 }],
  } }))
  const keys: string[] = []
  await page.route('**/api/inventory/4/adjustments/', async (route) => {
    const payload = route.request().postDataJSON()
    expect(payload.delta).toBe(-2)
    keys.push(payload.idempotency_key)
    if (keys.length === 1) await route.abort()
    else await route.fulfill({ status: 201, json: { quantity: 5 } })
  })
  await page.goto('/#/inventory')
  await page.getByRole('button', { name: 'Adjust HOME-M' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('spinbutton', { name: 'Quantity change' }).fill('-2')
  await dialog.getByLabel('Reason').fill('Stock count correction')
  await dialog.getByRole('button', { name: 'Save adjustment' }).click()
  await expect(dialog.getByRole('alert')).toBeVisible()
  await dialog.getByRole('button', { name: 'Save adjustment' }).click()
  await expect(dialog).toBeHidden()
  expect(keys).toHaveLength(2)
  expect(keys[1]).toBe(keys[0])
})

test('does not display the dashboard to a customer', async ({ page }) => {
  await page.route('**/api/users/me/', (route) => route.fulfill({ json: { ...admin, role: 'CUSTOMER' } }))
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Administrator access required' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Overview' })).toHaveCount(0)
})

test('inspects a stored receipt without performing a payment action', async ({ page }) => {
  await mockSession(page)
  await page.route('**/api/admin/receipts/**', (route) => route.fulfill({ json: {
    ...empty, count: 1, results: [{ id: 'receipt-1234', order_id: 'order-1234',
      customer_email: 'buyer@example.test', total: '120.00', currency: 'GBP',
      payment_reference: 'payment-1234', issued_at: '2026-12-01T10:00:00Z',
      lines: [{ sku: 'HOME-M', product_name: 'Home shirt', quantity: 2, unit_price: '60.00' }],
    }],
  } }))
  await page.goto('/#/receipts')
  await page.getByRole('button', { name: 'View receipt' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).toContainText('Home shirt')
  await expect(dialog).toContainText('payment-1234')
})

test('filters orders and uses navigation at a phone viewport', async ({ page }) => {
  await mockSession(page)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.route('**/api/admin/orders/**', (route) => route.fulfill({ json: empty }))
  await page.goto('/')
  await page.getByRole('button', { name: 'Open navigation' }).click()
  await page.getByRole('link', { name: 'Orders', exact: true }).click()
  const request = page.waitForRequest((req) => {
    const url = new URL(req.url())
    return url.pathname === '/api/admin/orders/' && url.searchParams.get('state') === 'paid'
  })
  await page.getByLabel('All order statuses').selectOption('paid')
  expect(new URL((await request).url()).searchParams.get('page')).toBe('1')
  await expect(page.getByText('No matching records')).toBeVisible()
})

test('keeps a protected deletion open and displays the conflict', async ({ page }) => {
  await mockSession(page)
  await page.route('**/api/categories/**', (route) => route.fulfill(route.request().method() === 'DELETE'
    ? { status: 409, json: { detail: 'Cannot delete a category that has associated products.' } }
    : { json: { ...empty, count: 1, results: [{ id: 1, name: 'Home kits', description: '' }] } }))
  await page.goto('/#/catalog')
  await page.getByRole('button', { name: 'Delete Home kits' }).click()
  const confirmation = page.getByRole('dialog')
  await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()
  await expect(confirmation.getByRole('alert')).toContainText('associated products')
  await confirmation.getByRole('button', { name: 'Cancel' }).click()
  await expect(page.getByRole('cell', { name: 'Home kits', exact: true })).toBeVisible()
})

test('guides an empty store to setup and asks for category names, not identifiers', async ({ page }) => {
  await mockSession(page)
  await page.route('**/api/admin/dashboard/', (route) => route.fulfill({ json: {
    ...overview, categories: 0, sizes: 0, products: 0, variants: 0, available_units: 0,
    low_stock_variants: 0, out_of_stock_variants: 0, recent_orders: [],
  } }))
  await page.route('**/api/products/**', (route) => route.fulfill({ json: empty }))
  await page.route('**/api/categories/**', (route) => route.fulfill({ json: {
    ...empty, count: 1, results: [{ id: 16, name: 'Teamwear' }],
  } }))
  await page.goto('/')
  const setup = page.getByRole('region', { name: 'Set up your store' })
  await expect(setup.getByRole('link', { name: 'Add a category' })).toBeVisible()
  await setup.getByRole('link', { name: 'Add a product' }).click()
  await page.getByRole('button', { name: 'New product' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).not.toContainText('Category ID')
  await dialog.getByRole('button', { name: 'Category: Choose a category' }).click()
  await dialog.getByRole('button', { name: 'Teamwear', exact: true }).click()
  await expect(dialog.getByRole('button', { name: 'Category: Teamwear' })).toBeVisible()
  await dialog.getByRole('button', { name: 'Help with Category' }).click()
  await expect(dialog.getByText('Choose the collection shoppers will browse.')).toBeVisible()
})

test('refreshes a rejected CSRF token before retrying the same sign-in', async ({ page }) => {
  await mockSession(page, false)
  let token = 0
  let attempts = 0
  await page.route('**/api/csrf/', (route) => route.fulfill({ json: { csrf_token: `token-${++token}` } }))
  await page.route('**/login/', async (route) => {
    attempts += 1
    expect(route.request().headers()['x-csrftoken']).toBe(`token-${attempts}`)
    if (attempts === 1) await route.fulfill({ status: 403, json: { code: 'csrf_failed' } })
    else await route.fallback()
  })
  await page.goto('/')
  await page.getByLabel('Email address').fill(admin.email)
  await page.getByLabel('Password', { exact: true }).fill('dashboard-only-fixture')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('heading', { name: 'Overview' })).toBeVisible()
  expect(attempts).toBe(2)
})
