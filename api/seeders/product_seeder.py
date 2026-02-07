from .base_seeder import Seeder
from products.models import Product
from users.models import CustomUser
from api.helpers import Utils

admin_email = Utils.admin_email


class ProductSeeder(Seeder):
    def run(self):
        admin_user = CustomUser.objects.get(email=admin_email)
        if admin_user:
            test_products = [
                {
                    'name': 'Wireless Headphones',
                    'creator_id': admin_user.id,
                    'price': 149.99,
                    'sale_price': 149.99,
                    'description': 'High-quality wireless headphones with noise cancellation.',
                    'image': 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e',
                    'category': 'electronics',
                    'rating': 4.5,
                    'stock': 50,
                    'featured': True,
                    'status': 'available',
                },
                {
                    'name': 'Smart Watch',
                    'creator_id': admin_user.id,
                    'price': 299.99,
                    'sale_price': 299.99,
                    'description': 'Latest smartwatch with health tracking features.',
                    'image': 'https://images.unsplash.com/photo-1523275335684-37898b6baf30',
                    'category': 'electronics',
                    'rating': 4.2,
                    'stock': 30,
                    'featured': True,
                    'status': 'available',
                },
                {
                    'name': 'Laptop Backpack',
                    'creator_id': admin_user.id,
                    'price': 59.99,
                    'sale_price': 59.99,
                    'description': 'Durable backpack with laptop compartment and USB charging port.',
                    'image': 'https://images.unsplash.com/photo-1553062407-98eeb64c6a62',
                    'category': 'accessories',
                    'rating': 4.8,
                    'stock': 100,
                    'featured': False,
                    'status': 'available',
                },
                {
                    'name': 'Bluetooth Speaker',
                    'creator_id': admin_user.id,
                    'price': 89.99,
                    'sale_price': 89.99,
                    'description': 'Portable speaker with rich sound and long battery life.',
                    'image': 'https://images.unsplash.com/photo-1567604524029-485b475a7801',
                    'category': 'electronics',
                    'rating': 4.3,
                    'stock': 45,
                    'featured': True,
                    'status': 'available',
                },
                {
                    'name': 'Smartphone Case',
                    'creator_id': admin_user.id,
                    'price': 19.99,
                    'sale_price': 19.99,
                    'description': 'Protective case for the latest smartphone models.',
                    'image': 'https://images.unsplash.com/photo-1535157412991-2ef801c1748b',
                    'category': 'accessories',
                    'rating': 4.0,
                    'stock': 200,
                    'featured': False,
                    'status': 'available',
                },
                {
                    'name': 'Smart Home Hub',
                    'creator_id': admin_user.id,
                    'price': 129.99,
                    'sale_price': 129.99,
                    'description': 'Control all your smart home devices from one central hub.',
                    'image': 'https://images.unsplash.com/photo-1558089687-f282ffcbc187',
                    'category': 'electronics',
                    'rating': 4.7,
                    'stock': 25,
                    'featured': True,
                    'status': 'available',
                },
                {
                    'name': 'Wireless Charger',
                    'creator_id': admin_user.id,
                    'price': 39.99,
                    'sale_price': 39.99,
                    'description': 'Fast wireless charger compatible with all Qi-enabled devices.',
                    'image': 'https://images.unsplash.com/photo-1608042314453-ae338d80c427',
                    'category': 'electronics',
                    'rating': 4.4,
                    'stock': 80,
                    'featured': False,
                    'status': 'available',
                },
                {
                    'name': 'Travel Pillow',
                    'creator_id': admin_user.id,
                    'price': 24.99,
                    'sale_price': 24.99,
                    'description': 'Memory foam travel pillow for comfortable journeys.',
                    'image': 'https://images.unsplash.com/photo-1520996729250-7d888a835cc7',
                    'category': 'travel',
                    'rating': 4.2,
                    'stock': 60,
                    'featured': False,
                    'status': 'available',
                }
            ]

            for product_data in test_products:
                if not Product.objects.filter(name=product_data['name'], category=product_data['category']).exists():
                    Product.objects.create(**product_data)
                    self.log_success(f"Created product: {product_data['name']} ({product_data['category']})")
                else:
                    self.log_warning(f"Product already exists: {product_data['name']} ({product_data['category']})")
        else:
            self.log_warning('Admin user does not exist. Please create an admin user first.')
