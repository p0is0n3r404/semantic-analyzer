"""
Test CLI for Dependency Parser
Basit test amaçlı komut satırı arayüzü
"""

import sys
import argparse
import json
from pathlib import Path

# Parent dizini path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

from src.dependency_parser import DependencyParser
from src.utils.logger import logger


def main():
    parser = argparse.ArgumentParser(
        description='Semantic Dependency Analyzer - Test CLI',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('package', help='Package name')
    parser.add_argument('--version', '-v', help='Package version (optional)')
    parser.add_argument('--ecosystem', '-e', choices=['pypi', 'npm'], default='pypi',
                       help='Package ecosystem (default: pypi)')
    parser.add_argument('--depth', '-d', type=int, default=2,
                       help='Max dependency depth (default: 2)')
    parser.add_argument('--output', '-o', help='Output JSON file')
    parser.add_argument('--tree', action='store_true', help='Show dependency tree')
    parser.add_argument('--analyze', action='store_true', help='Full package analysis')
    
    args = parser.parse_args()
    
    # Dependency parser oluştur
    dep_parser = DependencyParser(max_depth=args.depth)
    
    if args.analyze:
        # Full analysis
        result = dep_parser.analyze_package(args.package, args.version, args.ecosystem)
        
        if result and args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2)
            logger.success(f"Analysis saved to {args.output}")
    
    elif args.tree:
        # Dependency tree
        tree = dep_parser.build_dependency_tree(args.package, args.version, args.ecosystem)
        
        if tree:
            print("\n" + "="*50)
            print("DEPENDENCY TREE")
            print("="*50)
            print_tree(tree)
            
            if args.output:
                with open(args.output, 'w', encoding='utf-8') as f:
                    json.dump(tree.to_dict(), f, indent=2)
                logger.success(f"Tree saved to {args.output}")
    
    else:
        # Simple parse
        node = dep_parser.parse_package(args.package, args.version, args.ecosystem)
        
        if node:
            logger.success(f"Package parsed: {node.name}@{node.version}")
            logger.info(f"Path: {node.path}")
            logger.info(f"Dependencies: {len(node.dependencies)}")


def print_tree(node, prefix="", is_last=True):
    """Dependency ağacını yazdır"""
    connector = "└── " if is_last else "├── "
    print(f"{prefix}{connector}{node.name}@{node.version}")
    
    children = node.dependencies
    for i, child in enumerate(children):
        extension = "    " if is_last else "│   "
        print_tree(child, prefix + extension, i == len(children) - 1)


if __name__ == '__main__':
    main()
