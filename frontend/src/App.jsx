import { useEffect, useState } from 'react'

const RESTAURANTS = ['mexican', 'pizza', 'hyderabad']
const CART = crypto.randomUUID()

async function api(path, options) {
  const res = await fetch('/api' + path, options)
  const data = await res.json()
  if (!res.ok) throw new Error(Array.isArray(data.detail) ? data.detail[0].msg : data.detail)
  return data
}

const money = (n) => `$${n.toFixed(2)}`

export default function App() {
  const [restaurant, setRestaurant] = useState(RESTAURANTS[0])
  const [query, setQuery] = useState('')
  const [menu, setMenu] = useState([])
  const [items, setItems] = useState([])
  const [totals, setTotals] = useState(null)
  const [discount, setDiscount] = useState(0)
  const [order, setOrder] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api(`/${restaurant}/menu?` + new URLSearchParams({ name: query }))
      .then((items) => !ignore && setMenu(items))
      .catch((e) => setError(e.message))
    return () => { ignore = true }
  }, [restaurant, query])

  useEffect(() => {
    if (!items.length) {
      setTotals(null)
      return
    }
    let ignore = false
    api(`/cart/${CART}/total?discount_percent=${Number(discount)}`)
      .then((t) => !ignore && setTotals(t))
      .catch((e) => !ignore && setError(e.message))
    return () => { ignore = true }
  }, [items, discount])

  async function run(action) {
    setError('')
    try {
      await action()
    } catch (e) {
      setError(e.message)
    }
  }

  const add = (item) => run(async () => {
    setOrder(null)
    const cart = await api(`/cart/${CART}/${restaurant}/add`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ item, quantity: 1 }),
    })
    setItems(cart.items)
  })

  const remove = (item) => run(async () => {
    setItems((await api(`/cart/${CART}/${encodeURIComponent(item)}`, { method: 'DELETE' })).items)
  })

  const clear = () => run(async () => {
    await api(`/cart/${CART}`, { method: 'DELETE' })
    setItems([])
  })

  const checkout = () => run(async () => {
    setOrder(await api(`/cart/${CART}/checkout?discount_percent=${Number(discount)}`, { method: 'POST' }))
    setItems([])
  })

  return (
    <main>
      <h1>Restaurant Ordering</h1>
      {error && <p className="error">{error}</p>}
      {order && <p className="success">Order #{order.id} placed. Total {money(order.total)}</p>}

      <div className="layout">
        <section>
          <div className="tabs">
            {RESTAURANTS.map((r) => (
              <button key={r} className={r === restaurant ? 'active' : ''} onClick={() => setRestaurant(r)}>
                {r}
              </button>
            ))}
          </div>
          <input placeholder="Search items" value={query} onChange={(e) => setQuery(e.target.value)} />

          <table>
            <thead>
              <tr><th>Item</th><th>Category</th><th>Size</th><th>Price</th><th></th></tr>
            </thead>
            <tbody>
              {menu.map((m) => (
                <tr key={m.id}>
                  <td>{m.item}{m.description && <small>{m.description}</small>}</td>
                  <td>{m.category}</td>
                  <td>{m.size}</td>
                  <td>{m.price == null ? '-' : money(m.price)}</td>
                  <td><button disabled={m.price == null} onClick={() => add(m.item)}>Add</button></td>
                </tr>
              ))}
            </tbody>
          </table>
          {menu.length === 0 && <p>No items found.</p>}
        </section>

        <aside>
          <h2>Cart {totals && <span>({totals.restaurant})</span>}</h2>
          {!items.length ? <p>Cart is empty.</p> : (
            <>
              {items.map((i) => (
                <div className="row" key={i.item}>
                  <span>{i.quantity} × {i.item}</span>
                  <span>{money(i.price * i.quantity)} <button onClick={() => remove(i.item)}>×</button></span>
                </div>
              ))}
              <label className="row">
                Discount %
                <input type="number" min="0" max="100" value={discount} onChange={(e) => { setError(''); setDiscount(e.target.value) }} />
              </label>
              {totals && (
                <>
                  <div className="row"><span>Subtotal</span><span>{money(totals.subtotal)}</span></div>
                  <div className="row"><span>Discount</span><span>-{money(totals.discount)}</span></div>
                  <div className="row"><span>Tax</span><span>{money(totals.tax)}</span></div>
                  <div className="row total"><span>Total</span><span>{money(totals.total)}</span></div>
                </>
              )}
              <button className="primary" onClick={checkout}>Checkout</button>
              <button onClick={clear}>Clear cart</button>
            </>
          )}
        </aside>
      </div>
    </main>
  )
}
