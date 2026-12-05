import test from 'node:test'
import assert from 'node:assert/strict'
import { formatAzPhone, telHref } from '../src/utils/phone.ts'

test('formats normalised digits for display', () => {
  assert.equal(formatAzPhone('994501234567'), '+994 50 123 45 67')
})

test('empty and unexpected values', () => {
  assert.equal(formatAzPhone(''), '')
  assert.equal(formatAzPhone(null), '')
  assert.equal(formatAzPhone('12345'), '12345')
})

test('tel href', () => {
  assert.equal(telHref('994501234567'), 'tel:+994501234567')
  assert.equal(telHref(''), '')
})
