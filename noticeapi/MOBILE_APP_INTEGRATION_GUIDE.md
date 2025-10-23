# WordPress Integration API - Complete Mobile App Guide

## 🎯 **Overview**
This Django API workaround bypasses WilCity's endpoints and directly inserts listings into the WordPress database using the same credentials. It integrates seamlessly with your existing NoticeApp mobile application to create listings that are fully compatible with the WilCity theme.

## 🗄️ **Database Configuration**
The API uses the WordPress database configuration with the correct table prefix:

```python
DATABASES = {
    'wordpress': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'noticeboardco_maxi',
        'USER': 'noticeboardco_maxi',
        'PASSWORD': 'D.uA15d%u*[p',
        'HOST': 'localhost',
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }
    }
}

# WordPress table prefix
WORDPRESS_TABLE_PREFIX = 'M59jxEQP_'
```

## 📱 **Mobile App Integration - Complete Guide**

### **1. Authentication & User Management**

#### **Step 1: User Login (Existing NoticeApp Flow)**
```javascript
// Your existing mobile app login
const loginResponse = await fetch('https://noticeapi.noticeboard.co.zw/api/auth/login/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        email: 'user@example.com',
        password: 'userpassword'
    })
});

const { access_token, user } = await loginResponse.json();
// Store JWT token for API calls
localStorage.setItem('jwt_token', access_token);
```

#### **Step 2: Sync User to WordPress (One-time)**
```javascript
// Sync NoticeApp user to WordPress (creates WP user if needed)
const syncUser = async () => {
    try {
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/sync-user/', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`,
                'Content-Type': 'application/json'
            }
        });
        
        const result = await response.json();
        console.log('User synced:', result);
        return result;
    } catch (error) {
        console.error('User sync failed:', error);
    }
};

// Call this after successful login
await syncUser();
```

### **2. Category & Tag Management**

#### **Get Available Categories for Filtering**
```javascript
const getCategories = async () => {
    try {
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/categories/', {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`
            }
        });
        
        const categories = await response.json();
        console.log('Available categories:', categories);
        
        // Use in your category selection UI
        return categories;
    } catch (error) {
        console.error('Failed to get categories:', error);
    }
};

// Example usage in React Native
const CategorySelector = () => {
    const [categories, setCategories] = useState([]);
    
    useEffect(() => {
        getCategories().then(setCategories);
    }, []);
    
    return (
        <Picker
            selectedValue={selectedCategory}
            onValueChange={setSelectedCategory}
        >
            {categories.map(category => (
                <Picker.Item 
                    key={category.id} 
                    label={category.name} 
                    value={category.id} 
                />
            ))}
        </Picker>
    );
};
```

#### **Get Available Tags**
```javascript
const getTags = async () => {
    try {
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/tags/', {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`
            }
        });
        
        const tags = await response.json();
        return tags;
    } catch (error) {
        console.error('Failed to get tags:', error);
    }
};
```

#### **Create New Category (if needed)**
```javascript
const createCategory = async (name, description = '') => {
    try {
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/categories/create/', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                name: name,
                description: description
            })
        });
        
        const result = await response.json();
        console.log('Category created:', result);
        return result;
    } catch (error) {
        console.error('Failed to create category:', error);
    }
};
```

### **3. Complete Listing Creation**

#### **Basic Listing Creation**
```javascript
const createListing = async (listingData) => {
    try {
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/create/', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                title: listingData.title,
                description: listingData.description,
                tagline: listingData.tagline,
                phone: listingData.phone,
                email: listingData.email,
                website: listingData.website,
                address: listingData.address,
                lat: listingData.latitude,
                lng: listingData.longitude,
                categories: listingData.categories, // Array of category IDs
                tags: listingData.tags, // Array of tag IDs
                post_type: 'listing',
                plan_id: 1 // Default plan
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            console.log('Listing created successfully:', result);
            return result;
        } else {
            throw new Error(result.message);
        }
    } catch (error) {
        console.error('Failed to create listing:', error);
        throw error;
    }
};
```

#### **Advanced Listing with Images & Social Media**
```javascript
const createAdvancedListing = async (listingData) => {
    try {
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/create/', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                // Basic Info
                title: listingData.title,
                description: listingData.description,
                tagline: listingData.tagline,
                
                // Contact Info
                phone: listingData.phone,
                email: listingData.email,
                website: listingData.website,
                
                // Location
                address: listingData.address,
                lat: listingData.latitude,
                lng: listingData.longitude,
                
                // Pricing
                price_range: listingData.priceRange, // '$', '$$', '$$$', '$$$$'
                price_range_desc: listingData.priceDescription,
                minimum_price: listingData.minPrice,
                maximum_price: listingData.maxPrice,
                
                // Social Media
                social_networks: {
                    facebook: listingData.facebook,
                    twitter: listingData.twitter,
                    instagram: listingData.instagram,
                    linkedin: listingData.linkedin,
                    youtube: listingData.youtube
                },
                
                // Images & Media
                gallery: listingData.galleryImages.map(img => ({
                    src: img.url,
                    id: img.id,
                    fileName: img.fileName
                })),
                videos: listingData.videos.map(video => ({
                    src: video.url,
                    name: video.name
                })),
                cover_image: listingData.coverImageUrl,
                cover_image_id: listingData.coverImageId,
                logo: listingData.logoUrl,
                logo_id: listingData.logoId,
                
                // Business Hours
                business_hours: {
                    monday: {
                        firstOpenHour: listingData.mondayOpen || "09:00",
                        firstCloseHour: listingData.mondayClose || "17:00",
                        secondOpenHour: "",
                        secondCloseHour: ""
                    },
                    tuesday: {
                        firstOpenHour: listingData.tuesdayOpen || "09:00",
                        firstCloseHour: listingData.tuesdayClose || "17:00",
                        secondOpenHour: "",
                        secondCloseHour: ""
                    },
                    // ... repeat for all days
                },
                
                // Categories & Tags
                categories: listingData.categories,
                tags: listingData.tags,
                
                // Custom Fields
                custom_sections: {
                    amenities: listingData.amenities,
                    special_features: listingData.specialFeatures,
                    additional_info: listingData.additionalInfo
                },
                
                // Post Settings
                post_type: 'listing',
                plan_id: listingData.planId || 1
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            console.log('Advanced listing created:', result);
            return result;
        } else {
            throw new Error(result.message);
        }
    } catch (error) {
        console.error('Failed to create advanced listing:', error);
        throw error;
    }
};
```

### **4. React Native Implementation Example**

#### **Complete Listing Form Component**
```javascript
import React, { useState, useEffect } from 'react';
import { View, Text, TextInput, TouchableOpacity, ScrollView, Alert } from 'react-native';
import { Picker } from '@react-native-picker/picker';

const CreateListingScreen = () => {
    const [formData, setFormData] = useState({
        title: '',
        description: '',
        tagline: '',
        phone: '',
        email: '',
        website: '',
        address: '',
        latitude: '',
        longitude: '',
        priceRange: '$$',
        minPrice: '',
        maxPrice: '',
        facebook: '',
        instagram: '',
        categories: [],
        tags: []
    });
    
    const [categories, setCategories] = useState([]);
    const [tags, setTags] = useState([]);
    const [loading, setLoading] = useState(false);
    
    useEffect(() => {
        loadCategoriesAndTags();
    }, []);
    
    const loadCategoriesAndTags = async () => {
        try {
            const [categoriesRes, tagsRes] = await Promise.all([
                fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/categories/', {
                    headers: {
                        'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`
                    }
                }),
                fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/tags/', {
                    headers: {
                        'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`
                    }
                })
            ]);
            
            const categoriesData = await categoriesRes.json();
            const tagsData = await tagsRes.json();
            
            setCategories(categoriesData);
            setTags(tagsData);
        } catch (error) {
            console.error('Failed to load categories/tags:', error);
        }
    };
    
    const handleSubmit = async () => {
        if (!formData.title || !formData.description) {
            Alert.alert('Error', 'Please fill in required fields');
            return;
        }
        
        setLoading(true);
        
        try {
            const result = await createListing(formData);
            
            Alert.alert(
                'Success', 
                `Listing created successfully!\nWordPress ID: ${result.wp_listing_id}`,
                [{ text: 'OK', onPress: () => navigation.goBack() }]
            );
        } catch (error) {
            Alert.alert('Error', error.message);
        } finally {
            setLoading(false);
        }
    };
    
    return (
        <ScrollView style={{ flex: 1, padding: 20 }}>
            <Text style={{ fontSize: 24, fontWeight: 'bold', marginBottom: 20 }}>
                Create New Listing
            </Text>
            
            {/* Basic Information */}
            <Text style={{ fontSize: 18, fontWeight: 'bold', marginBottom: 10 }}>
                Basic Information
            </Text>
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10 }}
                placeholder="Listing Title *"
                value={formData.title}
                onChangeText={(text) => setFormData({...formData, title: text})}
            />
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10 }}
                placeholder="Tagline"
                value={formData.tagline}
                onChangeText={(text) => setFormData({...formData, tagline: text})}
            />
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10, height: 100 }}
                placeholder="Description *"
                value={formData.description}
                onChangeText={(text) => setFormData({...formData, description: text})}
                multiline
            />
            
            {/* Contact Information */}
            <Text style={{ fontSize: 18, fontWeight: 'bold', marginBottom: 10, marginTop: 20 }}>
                Contact Information
            </Text>
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10 }}
                placeholder="Phone Number"
                value={formData.phone}
                onChangeText={(text) => setFormData({...formData, phone: text})}
            />
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10 }}
                placeholder="Email"
                value={formData.email}
                onChangeText={(text) => setFormData({...formData, email: text})}
                keyboardType="email-address"
            />
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10 }}
                placeholder="Website"
                value={formData.website}
                onChangeText={(text) => setFormData({...formData, website: text})}
            />
            
            {/* Location */}
            <Text style={{ fontSize: 18, fontWeight: 'bold', marginBottom: 10, marginTop: 20 }}>
                Location
            </Text>
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10 }}
                placeholder="Address"
                value={formData.address}
                onChangeText={(text) => setFormData({...formData, address: text})}
            />
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10 }}
                placeholder="Latitude"
                value={formData.latitude}
                onChangeText={(text) => setFormData({...formData, latitude: text})}
                keyboardType="numeric"
            />
            
            <TextInput
                style={{ borderWidth: 1, padding: 10, marginBottom: 10 }}
                placeholder="Longitude"
                value={formData.longitude}
                onChangeText={(text) => setFormData({...formData, longitude: text})}
                keyboardType="numeric"
            />
            
            {/* Categories */}
            <Text style={{ fontSize: 18, fontWeight: 'bold', marginBottom: 10, marginTop: 20 }}>
                Categories
            </Text>
            
            <Picker
                selectedValue={formData.categories[0] || ''}
                onValueChange={(value) => setFormData({...formData, categories: [value]})}
            >
                <Picker.Item label="Select Category" value="" />
                {categories.map(category => (
                    <Picker.Item 
                        key={category.id} 
                        label={category.name} 
                        value={category.id} 
                    />
                ))}
            </Picker>
            
            {/* Submit Button */}
            <TouchableOpacity
                style={{
                    backgroundColor: '#007AFF',
                    padding: 15,
                    borderRadius: 8,
                    marginTop: 30,
                    alignItems: 'center'
                }}
                onPress={handleSubmit}
                disabled={loading}
            >
                <Text style={{ color: 'white', fontSize: 18, fontWeight: 'bold' }}>
                    {loading ? 'Creating...' : 'Create Listing'}
                </Text>
            </TouchableOpacity>
        </ScrollView>
    );
};

export default CreateListingScreen;
```

### **5. Image Upload Integration**

#### **Upload Images to Your Server First**
```javascript
const uploadImage = async (imageUri) => {
    try {
        const formData = new FormData();
        formData.append('image', {
            uri: imageUri,
            type: 'image/jpeg',
            name: 'image.jpg'
        });
        
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/upload/image/', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`,
                'Content-Type': 'multipart/form-data'
            },
            body: formData
        });
        
        const result = await response.json();
        return result; // { url: 'https://...', id: '123' }
    } catch (error) {
        console.error('Image upload failed:', error);
        throw error;
    }
};

// Use in listing creation
const createListingWithImages = async (listingData, imageUris) => {
    try {
        // Upload images first
        const uploadedImages = await Promise.all(
            imageUris.map(uploadImage)
        );
        
        // Create listing with image URLs
        const listingWithImages = {
            ...listingData,
            gallery: uploadedImages.map(img => ({
                src: img.url,
                id: img.id,
                fileName: img.fileName
            })),
            cover_image: uploadedImages[0]?.url,
            cover_image_id: uploadedImages[0]?.id
        };
        
        return await createAdvancedListing(listingWithImages);
    } catch (error) {
        console.error('Failed to create listing with images:', error);
        throw error;
    }
};
```

### **6. Error Handling & Validation**

#### **Comprehensive Error Handling**
```javascript
const handleApiError = (error, response) => {
    if (!response.ok) {
        switch (response.status) {
            case 400:
                return 'Invalid data provided. Please check your input.';
            case 401:
                return 'Authentication failed. Please login again.';
            case 403:
                return 'You do not have permission to perform this action.';
            case 404:
                return 'Resource not found.';
            case 500:
                return 'Server error. Please try again later.';
            default:
                return 'An unexpected error occurred.';
        }
    }
    return error.message || 'Unknown error occurred.';
};

const createListingWithErrorHandling = async (listingData) => {
    try {
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/create/', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('jwt_token')}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(listingData)
        });
        
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(handleApiError(new Error(result.message), response));
        }
        
        return result;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
};
```

### **7. Offline Support & Sync**

#### **Offline Listing Creation**
```javascript
// Store listing data locally when offline
const saveListingOffline = async (listingData) => {
    try {
        const offlineListings = await AsyncStorage.getItem('offline_listings') || '[]';
        const listings = JSON.parse(offlineListings);
        
        listings.push({
            ...listingData,
            id: Date.now(),
            created_at: new Date().toISOString(),
            synced: false
        });
        
        await AsyncStorage.setItem('offline_listings', JSON.stringify(listings));
        return true;
    } catch (error) {
        console.error('Failed to save offline listing:', error);
        return false;
    }
};

// Sync offline listings when back online
const syncOfflineListings = async () => {
    try {
        const offlineListings = await AsyncStorage.getItem('offline_listings') || '[]';
        const listings = JSON.parse(offlineListings);
        
        const unsyncedListings = listings.filter(listing => !listing.synced);
        
        for (const listing of unsyncedListings) {
            try {
                await createListingWithErrorHandling(listing);
                
                // Mark as synced
                listing.synced = true;
                await AsyncStorage.setItem('offline_listings', JSON.stringify(listings));
                
                console.log(`Synced listing: ${listing.title}`);
            } catch (error) {
                console.error(`Failed to sync listing ${listing.title}:`, error);
            }
        }
    } catch (error) {
        console.error('Failed to sync offline listings:', error);
    }
};
```

## 🌐 **External System Integration**

### **API Key Authentication for External Apps**
```javascript
// For external systems (web apps, other mobile apps, etc.)
const createExternalListing = async (listingData, apiKey) => {
    try {
        const response = await fetch('https://noticeapi.noticeboard.co.zw/api/wordpress/external/create/', {
            method: 'POST',
            headers: {
                'X-API-Key': apiKey,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                email: listingData.userEmail,
                display_name: listingData.userName,
                title: listingData.title,
                description: listingData.description,
                phone: listingData.phone,
                address: listingData.address,
                categories: listingData.categories,
                post_type: 'listing'
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            console.log('External listing created:', result);
            return result;
        } else {
            throw new Error(result.message);
        }
    } catch (error) {
        console.error('Failed to create external listing:', error);
        throw error;
    }
};
```

## 📊 **Complete API Endpoints Reference**

### **Authentication Required Endpoints**
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/wordpress/create/` | Create new listing |
| PUT | `/api/wordpress/update/{id}/` | Update existing listing |
| GET | `/api/wordpress/get/{id}/` | Get listing details |
| POST | `/api/wordpress/sync/` | Sync NoticeApp listings |
| GET | `/api/wordpress/categories/` | Get all categories |
| GET | `/api/wordpress/tags/` | Get all tags |
| POST | `/api/wordpress/categories/create/` | Create new category |
| POST | `/api/wordpress/tags/create/` | Create new tag |
| POST | `/api/wordpress/sync-user/` | Sync user to WordPress |

### **External API Endpoints**
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/wordpress/external/create/` | Create listing (API Key auth) |

## 🔧 **Testing & Debugging**

### **Test Script for Mobile App**
```javascript
const testWordPressIntegration = async () => {
    console.log('Testing WordPress Integration...');
    
    try {
        // 1. Test user sync
        console.log('1. Testing user sync...');
        const syncResult = await syncUser();
        console.log('User sync result:', syncResult);
        
        // 2. Test category retrieval
        console.log('2. Testing category retrieval...');
        const categories = await getCategories();
        console.log('Categories:', categories);
        
        // 3. Test listing creation
        console.log('3. Testing listing creation...');
        const testListing = {
            title: 'Test Mobile Listing',
            description: 'This is a test listing created from mobile app',
            tagline: 'Mobile Test',
            phone: '+263 77 123 4567',
            address: 'Test Address, Harare',
            categories: categories.length > 0 ? [categories[0].id] : [],
            post_type: 'listing'
        };
        
        const listingResult = await createListing(testListing);
        console.log('Listing creation result:', listingResult);
        
        console.log('✅ All tests passed!');
        return true;
    } catch (error) {
        console.error('❌ Test failed:', error);
        return false;
    }
};

// Run tests
testWordPressIntegration();
```

## 🚀 **Production Deployment Checklist**

### **1. Server Configuration**
- [ ] Update API key in production
- [ ] Configure HTTPS
- [ ] Set up proper CORS headers
- [ ] Enable rate limiting
- [ ] Configure logging

### **2. Mobile App Updates**
- [ ] Update API endpoints to production URLs
- [ ] Implement proper error handling
- [ ] Add offline support
- [ ] Test image upload functionality
- [ ] Validate all form fields

### **3. Database Setup**
- [ ] Verify WordPress database connection
- [ ] Test table prefix configuration
- [ ] Create backup procedures
- [ ] Monitor database performance

## 📈 **Performance Optimization**

### **Caching Strategy**
```javascript
// Cache categories and tags
const cacheCategories = async () => {
    const categories = await getCategories();
    await AsyncStorage.setItem('cached_categories', JSON.stringify(categories));
};

const getCachedCategories = async () => {
    try {
        const cached = await AsyncStorage.getItem('cached_categories');
        if (cached) {
            return JSON.parse(cached);
        }
    } catch (error) {
        console.error('Failed to get cached categories:', error);
    }
    
    return await getCategories();
};
```

### **Batch Operations**
```javascript
// Create multiple listings efficiently
const createMultipleListings = async (listings) => {
    const results = [];
    
    for (const listing of listings) {
        try {
            const result = await createListing(listing);
            results.push({ success: true, data: result });
        } catch (error) {
            results.push({ success: false, error: error.message });
        }
    }
    
    return results;
};
```

## 🎯 **Key Benefits Summary**

1. **✅ Complete Bypass** - No dependency on WilCity API
2. **✅ Direct Database Access** - Uses your existing WordPress database
3. **✅ Auto User Creation** - Creates WordPress users automatically
4. **✅ Full Compatibility** - Works with existing WilCity theme
5. **✅ Mobile Optimized** - Designed for mobile app integration
6. **✅ External API Support** - Can be used by any system
7. **✅ Category Management** - Full taxonomy support
8. **✅ Image Upload** - Complete media handling
9. **✅ Offline Support** - Works offline with sync
10. **✅ Error Handling** - Comprehensive error management

## 📞 **Next Steps**

1. **Test the API** using the provided examples
2. **Update your mobile app** to use the new endpoints
3. **Deploy to production** server
4. **Configure API keys** for external access
5. **Start creating listings** via the workaround!

**🎉 You now have a complete WordPress listing creation system that bypasses WilCity and works seamlessly with your mobile app!**
