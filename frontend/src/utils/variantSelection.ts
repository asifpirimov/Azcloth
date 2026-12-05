export type Variant = {
  id: number
  size: string | null
  color: string | null
  price: string | number
  stock: number
}

export type QuickAddMode = 'none' | 'direct' | 'sheet'

export function hasColor(v: Variant): boolean {
  return v.color !== null && v.color !== '' && v.color !== 'null'
}

export function sizesOf(variants: Variant[]): string[] {
  const seen: string[] = []
  for (const v of variants) {
    if (v.size !== null && !seen.includes(v.size)) seen.push(v.size)
  }
  return seen
}

export function colorsForSize(variants: Variant[], size: string): string[] {
  const colors: string[] = []
  for (const v of variants) {
    if (v.size === size && hasColor(v) && v.color !== null && !colors.includes(v.color)) {
      colors.push(v.color)
    }
  }
  return colors
}

export function isSizeAvailable(variants: Variant[], size: string): boolean {
  return variants.some((v) => v.size === size && v.stock > 0)
}

export function findVariant(
  variants: Variant[],
  size: string,
  color: string | null,
): Variant | undefined {
  return variants.find((v) => v.size === size && (color === null || v.color === color))
}

export function firstInStock(variants: Variant[]): Variant | undefined {
  return variants.find((v) => v.stock > 0)
}

export function quickAddMode(variants: Variant[] | undefined): QuickAddMode {
  if (!variants || variants.length === 0) return 'none'
  if (!variants.some((v) => v.stock > 0)) return 'none'
  if (variants.length === 1) return 'direct'
  return 'sheet'
}
