#!/usr/bin/env python3
"""
Ubuntu-Inspired Image Fetcher
A comprehensive Python script that downloads images from URLs with enhanced features.

This script embodies Ubuntu principles:
- Humanity: Respectful error handling and user-friendly interface
- Community: Helping organize shared resources
- Connection: Bridging digital content with local storage

Features:
- Download images from single or multiple URLs
- Automatic file naming and organization
- Duplicate detection and handling
- Safety checks for file types and sizes
- HTTP header analysis
- Progress tracking and detailed logging
- Interactive mode for easy use


"""

import requests
import os
import hashlib
import mimetypes
from urllib.parse import urlparse, unquote
from pathlib import Path
import time
from typing import List, Dict, Optional, Tuple

class UbuntuImageFetcher:
    """
    A comprehensive image fetcher that downloads images with Ubuntu-inspired principles.
    """
    
    def __init__(self, download_dir: str = "downloaded_images"):
        """
        Initialize the Ubuntu Image Fetcher.
        
        Args:
            download_dir (str): Directory to save downloaded images
        """
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)
        self.downloaded_files = {}  # Hash -> filename mapping for duplicate detection
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Ubuntu-Image-Fetcher/1.0 (Educational Purpose)'
        })
        
        # Supported image formats
        self.supported_formats = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg'}
        
        print(f"🐧 Ubuntu Image Fetcher initialized")
        print(f"📁 Download directory: {self.download_dir.absolute()}")
        print("=" * 50)
    
    def get_file_hash(self, content: bytes) -> str:
        """Calculate SHA-256 hash of file content for duplicate detection."""
        return hashlib.sha256(content).hexdigest()[:16]  # First 16 chars for brevity
    
    def extract_filename_from_url(self, url: str) -> str:
        """
        Extract a meaningful filename from URL.
        
        Args:
            url (str): The image URL
            
        Returns:
            str: Extracted filename
        """
        parsed_url = urlparse(url)
        path = unquote(parsed_url.path)
        
        if path and path != '/':
            filename = os.path.basename(path)
            if '.' in filename:
                return filename
        
        # Fallback: use domain + timestamp
        domain = parsed_url.netloc.replace('www.', '').replace('.', '_')
        timestamp = int(time.time())
        return f"{domain}_{timestamp}.jpg"
    
    def analyze_http_headers(self, response: requests.Response) -> Dict[str, str]:
        """
        Analyze HTTP headers for useful information.
        
        Args:
            response: HTTP response object
            
        Returns:
            Dict containing analyzed header information
        """
        headers_info = {
            'content_type': response.headers.get('content-type', 'unknown'),
            'content_length': response.headers.get('content-length', 'unknown'),
            'server': response.headers.get('server', 'unknown'),
            'last_modified': response.headers.get('last-modified', 'unknown')
        }
        
        # Determine file extension from content type
        content_type = headers_info['content_type'].split(';')[0]
        extension = mimetypes.guess_extension(content_type)
        if extension:
            headers_info['suggested_extension'] = extension
        
        return headers_info
    
    def is_safe_to_download(self, response: requests.Response, max_size_mb: int = 50) -> Tuple[bool, str]:
        """
        Check if the file is safe to download.
        
        Args:
            response: HTTP response object
            max_size_mb: Maximum file size in MB
            
        Returns:
            Tuple of (is_safe, reason)
        """
        # Check content type
        content_type = response.headers.get('content-type', '').lower()
        if not any(img_type in content_type for img_type in ['image', 'jpeg', 'png', 'gif', 'webp']):
            return False, f"Not an image file (content-type: {content_type})"
        
        # Check file size
        content_length = response.headers.get('content-length')
        if content_length:
            size_mb = int(content_length) / (1024 * 1024)
            if size_mb > max_size_mb:
                return False, f"File too large ({size_mb:.1f}MB > {max_size_mb}MB)"
        
        return True, "Safe to download"
    
    def download_image(self, url: str, custom_filename: Optional[str] = None) -> Dict[str, any]:
        """
        Download a single image with comprehensive error handling and analysis.
        
        Args:
            url (str): Image URL to download
            custom_filename (str, optional): Custom filename to use
            
        Returns:
            Dict containing download result information
        """
        result = {
            'url': url,
            'success': False,
            'filename': None,
            'filepath': None,
            'size_bytes': 0,
            'is_duplicate': False,
            'error': None,
            'headers_info': {},
            'download_time': 0
        }
        
        start_time = time.time()
        
        try:
            print(f"🔄 Fetching: {url}")
            
            # Make HEAD request first to check headers
            head_response = self.session.head(url, timeout=10, allow_redirects=True)
            if head_response.status_code == 405:  # Method not allowed, try GET
                response = self.session.get(url, timeout=30, stream=True)
            else:
                head_response.raise_for_status()
                result['headers_info'] = self.analyze_http_headers(head_response)
                
                # Safety check
                is_safe, safety_reason = self.is_safe_to_download(head_response)
                if not is_safe:
                    result['error'] = f"Safety check failed: {safety_reason}"
                    print(f"⚠️  {result['error']}")
                    return result
                
                # Now download the actual content
                response = self.session.get(url, timeout=30)
            
            response.raise_for_status()
            
            # Get content and analyze
            content = response.content
            result['size_bytes'] = len(content)
            result['headers_info'] = self.analyze_http_headers(response)
            
            # Check for duplicates
            file_hash = self.get_file_hash(content)
            if file_hash in self.downloaded_files:
                result['is_duplicate'] = True
                result['filename'] = self.downloaded_files[file_hash]
                result['filepath'] = str(self.download_dir / result['filename'])
                print(f"🔄 Duplicate detected: {result['filename']}")
                result['success'] = True
                return result
            
            # Determine filename
            if custom_filename:
                filename = custom_filename
            else:
                filename = self.extract_filename_from_url(url)
                
                # Add proper extension if missing
                suggested_ext = result['headers_info'].get('suggested_extension')
                if suggested_ext and not filename.lower().endswith(tuple(self.supported_formats)):
                    name_part = os.path.splitext(filename)[0]
                    filename = f"{name_part}{suggested_ext}"
            
            # Handle filename conflicts
            original_filename = filename
            counter = 1
            while (self.download_dir / filename).exists():
                name_part, ext = os.path.splitext(original_filename)
                filename = f"{name_part}_{counter}{ext}"
                counter += 1
            
            # Save the file
            filepath = self.download_dir / filename
            with open(filepath, 'wb') as f:
                f.write(content)
            
            # Record successful download
            self.downloaded_files[file_hash] = filename
            result.update({
                'success': True,
                'filename': filename,
                'filepath': str(filepath),
                'download_time': time.time() - start_time
            })
            
            print(f"✅ Downloaded: {filename} ({result['size_bytes']:,} bytes)")
            
        except requests.exceptions.RequestException as e:
            result['error'] = f"Network error: {str(e)}"
            print(f"❌ Network error: {str(e)}")
        except Exception as e:
            result['error'] = f"Unexpected error: {str(e)}"
            print(f"❌ Unexpected error: {str(e)}")
        
        result['download_time'] = time.time() - start_time
        return result
    
    def download_multiple_images(self, urls: List[str]) -> List[Dict[str, any]]:
        """
        Download multiple images with progress tracking.
        
        Args:
            urls (List[str]): List of image URLs
            
        Returns:
            List of download result dictionaries
        """
        results = []
        total_urls = len(urls)
        
        print(f"🚀 Starting batch download of {total_urls} images")
        print("=" * 50)
        
        for i, url in enumerate(urls, 1):
            print(f"\n📥 Progress: {i}/{total_urls}")
            result = self.download_image(url.strip())
            results.append(result)
            
            # Brief pause between downloads to be respectful
            if i < total_urls:
                time.sleep(0.5)
        
        return results
    
    def print_summary(self, results: List[Dict[str, any]]):
        """
        Print a comprehensive summary of download results.
        
        Args:
            results: List of download result dictionaries
        """
        print("\n" + "=" * 50)
        print("📊 DOWNLOAD SUMMARY")
        print("=" * 50)
        
        successful = [r for r in results if r['success']]
        failed = [r for r in results if not r['success']]
        duplicates = [r for r in results if r['is_duplicate']]
        
        print(f"✅ Successful downloads: {len(successful)}")
        print(f"🔄 Duplicates skipped: {len(duplicates)}")
        print(f"❌ Failed downloads: {len(failed)}")
        print(f"📁 Total files in directory: {len(list(self.download_dir.glob('*')))}")
        
        if successful:
            total_size = sum(r['size_bytes'] for r in successful if not r['is_duplicate'])
            total_time = sum(r['download_time'] for r in results)
            print(f"💾 Total size downloaded: {total_size:,} bytes ({total_size/1024/1024:.2f} MB)")
            print(f"⏱️  Total time: {total_time:.2f} seconds")
        
        if failed:
            print(f"\n❌ Failed Downloads:")
            for result in failed:
                print(f"   • {result['url']}: {result['error']}")
        
        print(f"\n📁 Files saved to: {self.download_dir.absolute()}")


def interactive_mode():
    """Run the image fetcher in interactive mode."""
    print("🐧 Welcome to Ubuntu Image Fetcher!")
    print("This tool helps you download images with Ubuntu principles of humanity and community.")
    print()
    
    fetcher = UbuntuImageFetcher()
    
    while True:
        print("\nChoose an option:")
        print("1. Download single image")
        print("2. Download multiple images")
        print("3. Exit")
        
        choice = input("\nEnter your choice (1-3): ").strip()
        
        if choice == '1':
            url = input("Enter image URL: ").strip()
            if url:
                custom_name = input("Custom filename (press Enter to auto-generate): ").strip()
                result = fetcher.download_image(url, custom_name if custom_name else None)
                fetcher.print_summary([result])
        
        elif choice == '2':
            print("Enter image URLs (one per line, empty line to finish):")
            urls = []
            while True:
                url = input().strip()
                if not url:
                    break
                urls.append(url)
            
            if urls:
                results = fetcher.download_multiple_images(urls)
                fetcher.print_summary(results)
            else:
                print("No URLs provided.")
        
        elif choice == '3':
            print("Thank you for using Ubuntu Image Fetcher! 🐧")
            break
        
        else:
            print("Invalid choice. Please enter 1, 2, or 3.")


def demo_mode():
    """Run a demonstration with sample URLs."""
    print("🎯 Running Ubuntu Image Fetcher Demo")
    
    # Sample URLs for demonstration
    demo_urls = [
        "https://unsplash.com/photos/a-brown-and-black-abstract-design-on-a-black-background-2lmnaQQBHH4",
        "https://unsplash.com/photos/white-sweater-folded-on-a-coral-armchair-in-a-room-lstt3exjBr8",
    ]
    
    fetcher = UbuntuImageFetcher("demo_downloads")
    results = fetcher.download_multiple_images(demo_urls)
    fetcher.print_summary(results)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        demo_mode()
    else:
        interactive_mode()
