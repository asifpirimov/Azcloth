export type NewVariant = { size: string; color: string; price: string; stock: number }

export const cellKey = (size: string, color: string): string => `${size}\u0000${color}`

export const buildVariants = (
  sizes: string[],
  colors: string[],
  price: string,
  stock: Record<string, string>,
): NewVariant[] => {
  const rowSizes = sizes.length ? sizes : ['']
  const colList = colors.length ? colors : ['']
  const out: NewVariant[] = []
  for (const size of rowSizes) {
    for (const color of colList) {
      const qty = parseInt(stock[cellKey(size, color)] ?? '', 10)
      if (Number.isFinite(qty) && qty >= 1) {
        out.push({ size: size.trim(), color: color.trim(), price, stock: qty })
      }
    }
  }
  return out
}

export const addOption = (list: string[], value: string): string[] => {
  const v = value.trim()
  if (!v) return list
  if (list.some((x) => x.toLowerCase() === v.toLowerCase())) return list
  return [...list, v]
}
