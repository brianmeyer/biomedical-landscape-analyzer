#!/bin/bash

# GitHub setup script for biomedical-landscape-analyzer
# Replace YOUR_USERNAME with your actual GitHub username

echo "🚀 Setting up GitHub repository..."

# Add remote origin (replace YOUR_USERNAME with your GitHub username)
read -p "Enter your GitHub username: " USERNAME
git remote add origin https://github.com/$USERNAME/biomedical-landscape-analyzer.git

# Push to GitHub
git push -u origin main

echo "✅ Repository pushed to GitHub!"
echo "🔗 Repository URL: https://github.com/$USERNAME/biomedical-landscape-analyzer"
echo ""
echo "📋 Next steps:"
echo "1. Add your GitHub repository URL to README if desired"
echo "2. Set up GitHub Actions for CI/CD (optional)"
echo "3. Add collaborators if this is a team project"
echo "4. Create issues for future enhancements"