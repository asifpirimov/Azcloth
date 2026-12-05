import test from 'node:test'
import assert from 'node:assert/strict'
import {
  sizesOf,
  colorsForSize,
  isSizeAvailable,
  findVariant,
  firstInStock,
  quickAddMode,
} from '../src/utils/variantSelection.ts'

const V = [
  { id: 1, size: 'S', color: 'Qara', price: '20.00', stock: 0 },
  { id: 2, size: 'S', color: 'Ağ', price: '20.00', stock: 2 },
  { id: 3, size: 'M', color: 'Qara', price: '20.00', stock: 0 },
  { id: 4, size: 'L', color: null, price: '20.00', stock: 5 },
  { id: 5, size: 'L', color: 'null', price: '20.00', stock: 1 },
]

test('sizesOf returns unique sizes in first-seen order', () => {
  assert.deepEqual(sizesOf(V), ['S', 'M', 'L'])
})

test('colorsForSize ignores empty colours', () => {
  assert.deepEqual(colorsForSize(V, 'L'), [])
  assert.deepEqual(colorsForSize(V, 'S'), ['Qara', 'Ağ'])
})

test('isSizeAvailable', () => {
  assert.equal(isSizeAvailable(V, 'M'), false)
  assert.equal(isSizeAvailable(V, 'S'), true)
})

test('firstInStock skips sold-out size', () => {
  assert.equal(firstInStock(V)?.id, 2)
})

test('findVariant', () => {
  assert.equal(findVariant(V, 'S', 'Ağ')?.id, 2)
  assert.equal(findVariant(V, 'L', null)?.id, 4)
})

test("quickAddMode returns 'none' for no variants", () => {
  assert.equal(quickAddMode(undefined), 'none')
  assert.equal(quickAddMode([]), 'none')
  assert.equal(quickAddMode([{ ...V[0] }]), 'none')
})

test('quickAddMode', () => {
  assert.equal(quickAddMode([V[1]]), 'direct')
  assert.equal(quickAddMode(V), 'sheet')
})
