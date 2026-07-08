# Decisions Log

## Product

RageReceipt is a funny receipt generator for private rage dumps and comedic emotional reset.

## Business model

The code is MIT open source. Anyone can use the GitHub project freely by
self-hosting it.

The hosted version is paid-only supportware:
- $1/month billed monthly
- $10/year billed yearly

This is positioned as support for the creator and convenience hosting. The code
remains MIT licensed and self-hostable, but the hosted app does not offer free
or anonymous generation.

## Stack

- Python FastAPI backend
- Flutter frontend
- Self-hosted on personal server
- SQLite for MVP
- Lemon Squeezy checkout
- Grok API for AI generation

## Usage

- Unpaid or anonymous hosted users: 0 receipts
- Paid hosted users: 10 receipts/day

## AI approach

Use AI + template hybrid.

Backend owns the format. Grok fills funny content. Template fallback works if Grok fails.

## Privacy

Receipts are private by default. Public weekly receipts require explicit opt-in and admin approval.
