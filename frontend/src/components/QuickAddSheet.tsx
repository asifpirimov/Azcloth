import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { X } from 'lucide-react'
import { useCart } from '../context/CartContext'
import { fallbackToPlaceholder, getImageUrl } from '../utils/url'
import {
  colorsForSize,
  findVariant,
  firstInStock,
  isSizeAvailable,
  sizesOf,
  type Variant,
} from '../utils/variantSelection'

type QuickAddSheetProps = {
  product: any
  onClose: () => void
  onAdded: () => void
}

const chipBase =
  'min-h-11 min-w-11 px-4 flex items-center justify-center border-2 rounded-xl text-sm font-bold transition'
const chipOn = 'border-orange-500 text-orange-500 bg-orange-50'
const chipOff = 'border-gray-200 text-gray-600 hover:border-gray-300'
const chipDisabled = 'border-gray-100 text-gray-300 bg-gray-50 line-through cursor-not-allowed'

function pickVariant(variants: Variant[], size: string | null, color: string | null) {
  if (size === null) return firstInStock(variants)
  if (colorsForSize(variants, size).length > 0) return findVariant(variants, size, color)
  return (
    variants.find((v) => v.size === size && v.stock > 0) ?? findVariant(variants, size, null)
  )
}

function firstInStockColor(variants: Variant[], size: string): string | null {
  const colors = colorsForSize(variants, size)
  const inStock = colors.find((c) => findVariant(variants, size, c)!.stock > 0)
  return inStock ?? colors[0] ?? null
}

export default function QuickAddSheet({ product, onClose, onAdded }: QuickAddSheetProps) {
  const { addToCart } = useCart()
  const variants: Variant[] = product.variants ?? []
  const closeRef = useRef<HTMLButtonElement>(null)
  const onCloseRef = useRef(onClose)
  useEffect(() => {
    onCloseRef.current = onClose
  })

  const [size, setSize] = useState<string | null>(() => firstInStock(variants)?.size ?? null)
  const [color, setColor] = useState<string | null>(() => {
    const first = firstInStock(variants)
    return first ? firstInStockColor(variants, first.size ?? '') : null
  })

  const selected = pickVariant(variants, size, color)
  const inStock = !!selected && selected.stock > 0
  const sizes = sizesOf(variants).filter((s) => s !== '')
  const colors = size !== null ? colorsForSize(variants, size) : []

  useEffect(() => {
    const prevOverflow = document.body.style.overflow
    const prevFocus = document.activeElement as HTMLElement | null
    document.body.style.overflow = 'hidden'
    closeRef.current?.focus()
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onCloseRef.current()
    }
    document.addEventListener('keydown', onKey)
    return () => {
      document.body.style.overflow = prevOverflow
      document.removeEventListener('keydown', onKey)
      if (prevFocus && document.contains(prevFocus)) prevFocus.focus()
    }
  }, [])

  const chooseSize = (s: string) => {
    setSize(s)
    setColor(firstInStockColor(variants, s))
  }

  const handleAdd = () => {
    if (!selected || !inStock) return
    addToCart(product, selected, 1)
    onAdded()
    onClose()
  }

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-end md:items-center md:justify-center"
      onClick={(e) => e.stopPropagation()}
    >
      <div className="fixed inset-0 bg-black/40" onClick={onClose} aria-hidden="true" />
      <div
        role="dialog"
        aria-modal="true"
        aria-label={product.name}
        className="relative w-full md:max-w-md bg-white rounded-t-2xl md:rounded-2xl p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] max-h-[85dvh] overflow-y-auto shadow-xl"
      >
        <div className="flex items-start gap-3 mb-5">
          <img
            src={getImageUrl(product.main_image)}
            onError={fallbackToPlaceholder}
            alt=""
            className="w-16 h-16 rounded-xl object-cover bg-gray-100 shrink-0"
          />
          <div className="flex-1 min-w-0">
            <p className="font-bold text-gray-900 line-clamp-2">{product.name}</p>
            {selected && (
              <p className="text-lg font-bold text-orange-500">{selected.price} ₼</p>
            )}
          </div>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Bağla"
            className="w-11 h-11 -mt-1 -mr-2 flex items-center justify-center rounded-full text-gray-500 hover:bg-gray-100 shrink-0"
          >
            <X size={22} />
          </button>
        </div>

        {sizes.length > 0 && (
          <div className="mb-4">
            <h3 className="text-sm font-bold text-gray-900 mb-2">Ölçü</h3>
            <div className="flex gap-2 flex-wrap">
              {sizes.map((s) => {
                const available = isSizeAvailable(variants, s)
                return (
                  <button
                    key={s}
                    type="button"
                    disabled={!available}
                    aria-pressed={size === s}
                    onClick={() => chooseSize(s)}
                    className={`${chipBase} ${
                      !available ? chipDisabled : size === s ? chipOn : chipOff
                    }`}
                  >
                    {s}
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {colors.length > 0 && size !== null && (
          <div className="mb-4">
            <h3 className="text-sm font-bold text-gray-900 mb-2">Rəng</h3>
            <div className="flex gap-2 flex-wrap">
              {colors.map((c) => {
                const out = (findVariant(variants, size, c)?.stock ?? 0) === 0
                return (
                  <button
                    key={c}
                    type="button"
                    disabled={out}
                    aria-pressed={color === c}
                    onClick={() => setColor(c)}
                    className={`${chipBase} ${out ? chipDisabled : color === c ? chipOn : chipOff}`}
                  >
                    {c}
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {selected && (
          <p className={`text-xs font-bold mb-4 ${inStock ? 'text-gray-500' : 'text-red-500'}`}>
            {inStock ? `Anbarda ${selected.stock} ədəd qalıb` : 'Tükənib'}
          </p>
        )}

        <button
          type="button"
          onClick={handleAdd}
          disabled={!inStock}
          className="w-full min-h-12 rounded-xl bg-orange-500 text-white font-bold hover:bg-orange-600 transition disabled:bg-gray-200 disabled:text-gray-500 disabled:cursor-not-allowed"
        >
          {inStock ? 'Səbətə at' : 'Tükənib'}
        </button>
      </div>
    </div>,
    document.body,
  )
}
