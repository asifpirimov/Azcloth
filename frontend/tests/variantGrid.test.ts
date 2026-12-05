import test from 'node:test'
import assert from 'node:assert/strict'
import { buildVariants, addOption, cellKey, normalizePrice } from '../src/utils/variantGrid.ts'

test('buildVariants skips blank and 0', () => {
  const stock = {
    [cellKey('S', 'Qara')]: '5',
    [cellKey('S', 'Ağ')]: '',
    [cellKey('M', 'Qara')]: '0',
    [cellKey('M', 'Ağ')]: '2',
  }
  assert.deepEqual(buildVariants(['S', 'M'], ['Qara', 'Ağ'], '30', stock), [
    { size: 'S', color: 'Qara', price: '30', stock: 5 },
    { size: 'M', color: 'Ağ', price: '30', stock: 2 },
  ])
})

test('buildVariants with no colours', () => {
  assert.deepEqual(buildVariants(['S'], [], '30', { [cellKey('S', '')]: '3' }), [
    { size: 'S', color: '', price: '30', stock: 3 },
  ])
})

test('buildVariants with no sizes', () => {
  assert.deepEqual(buildVariants([], ['Qara'], '30', { [cellKey('', 'Qara')]: '1' }), [
    { size: '', color: 'Qara', price: '30', stock: 1 },
  ])
})

test('buildVariants with neither', () => {
  assert.deepEqual(buildVariants([], [], '30', { [cellKey('', '')]: '4' }), [
    { size: '', color: '', price: '30', stock: 4 },
  ])
})

test('cellKey is unambiguous', () => {
  assert.notEqual(cellKey('S', ''), cellKey('', 'S'))
  assert.notEqual(cellKey('a', 'b'), cellKey('', 'ab'))
})

test('buildVariants trims and dedupes', () => {
  assert.deepEqual(addOption(['M'], ' m '), ['M'])
  assert.deepEqual(addOption(['M'], '  '), ['M'])
  assert.deepEqual(addOption(['M'], ' XL '), ['M', 'XL'])
})

test('normalizePrice accepts comma or dot decimals', () => {
  assert.equal(normalizePrice('45,5'), '45.5')
  assert.equal(normalizePrice(' 45.50 '), '45.50')
  assert.equal(normalizePrice('20'), '20')
})

test('normalizePrice rejects zero, junk and more than 2 decimals', () => {
  assert.equal(normalizePrice(''), null)
  assert.equal(normalizePrice('0'), null)
  assert.equal(normalizePrice('0,00'), null)
  assert.equal(normalizePrice('abc'), null)
  assert.equal(normalizePrice('12.345'), null)
  assert.equal(normalizePrice('-5'), null)
  assert.equal(normalizePrice('1.2.3'), null)
})
