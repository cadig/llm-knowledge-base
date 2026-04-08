#!/bin/bash

# Setup script for creating a new knowledge base directory structure
# This is idempotent — safe to run multiple times

set -e

KB_ROOT="${KB_ROOT:-.}/kb"

echo "Creating knowledge base structure at: $KB_ROOT"

# Create all directories
mkdir -p "$KB_ROOT/raw/articles"
mkdir -p "$KB_ROOT/raw/papers"
mkdir -p "$KB_ROOT/raw/repos"
mkdir -p "$KB_ROOT/raw/images"
mkdir -p "$KB_ROOT/raw/datasets"

mkdir -p "$KB_ROOT/wiki/articles"
mkdir -p "$KB_ROOT/wiki/sources"

mkdir -p "$KB_ROOT/outputs"

echo "✓ Knowledge base directory structure created"
