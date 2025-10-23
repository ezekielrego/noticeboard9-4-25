import axios from 'axios';
import { loadSession } from './auth';

const WORDPRESS_API_BASE_URL = 'https://noticeapi.noticeboard.co.zw/api/wordpress';

// Create axios instance for WordPress API
const wordpressApi = axios.create({
  baseURL: WORDPRESS_API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Set authentication token
export function setWordPressAuthToken(token) {
  if (token) {
    wordpressApi.defaults.headers.common['Authorization'] = `Bearer ${token}`;
  } else {
    delete wordpressApi.defaults.headers.common['Authorization'];
  }
}

// Auto-set auth token from session
const initializeAuth = async () => {
  try {
    const session = await loadSession();
    if (session?.token) {
      setWordPressAuthToken(session.token);
    }
  } catch (error) {
    console.log('Failed to initialize WordPress API auth:', error);
  }
};

// Initialize auth on import
initializeAuth();

// WordPress API methods
export const wordpressApiService = {
  // Upload image to WordPress
  uploadImage: async (imageUrl, imageType = 'gallery') => {
    try {
      const session = await loadSession();
      if (!session?.token) {
        throw new Error('No authentication token available');
      }
      
      setWordPressAuthToken(session.token);
      
      console.log('WordPress API: Uploading image:', { imageUrl, imageType });
      
      const response = await wordpressApi.post('/upload-image/', {
        image_url: imageUrl,
        image_type: imageType
      });
      
      console.log('WordPress API: Image upload response:', response.data);
      return response.data;
    } catch (error) {
      console.log('WordPress API: Failed to upload image:', error);
      throw error;
    }
  },

  // Get categories for listing creation
  getCategories: async () => {
    try {
      // Ensure we have a valid token before making the request
      const session = await loadSession();
      console.log('WordPress API: Session check:', { 
        hasToken: !!session?.token, 
        tokenLength: session?.token?.length,
        tokenPreview: session?.token?.substring(0, 20) + '...'
      });
      
      if (!session?.token) {
        return { 
          success: false, 
          data: [], 
          message: 'Please log in to access categories',
          requiresAuth: true 
        };
      }
      
      // Set the token for this request
      setWordPressAuthToken(session.token);
      
      console.log('WordPress API: Making request to /categories/ with token');
      const response = await wordpressApi.get('/categories/');
      console.log('WordPress API: Categories response:', response.data);
      return response.data;
    } catch (error) {
      console.log('WordPress API: Failed to get categories:', error);
      console.log('WordPress API: Error details:', {
        status: error.response?.status,
        statusText: error.response?.statusText,
        data: error.response?.data,
        headers: error.response?.headers
      });
      
      // Handle different types of errors
      if (error.response?.status === 401) {
        return { 
          success: false, 
          data: [], 
          message: 'Authentication required. Please log in.',
          requiresAuth: true 
        };
      } else if (error.response?.status === 404) {
        return { 
          success: false, 
          data: [], 
          message: 'Categories endpoint not available yet',
          requiresAuth: false 
        };
      }
      
      // Return empty array as fallback
      return { 
        success: false, 
        data: [], 
        message: 'Failed to load categories. Please try again.',
        requiresAuth: false 
      };
    }
  },

  // Sync user to WordPress
  syncUser: async () => {
    try {
      const response = await wordpressApi.post('/sync-user/');
      return response.data;
    } catch (error) {
      console.log('Failed to sync user:', error);
      // Return success false but don't throw - user sync is not critical
      return { success: false, message: 'Failed to sync user, but listing creation may still work' };
    }
  },

  // Create listing
  createListing: async (listingData) => {
    try {
      // Ensure we have a valid token
      const session = await loadSession();
      console.log('WordPress API: Create listing - Session check:', { 
        hasToken: !!session?.token, 
        tokenLength: session?.token?.length 
      });
      
      if (!session?.token) {
        throw new Error('No authentication token available');
      }
      
      // Set the token for this request
      setWordPressAuthToken(session.token);
      
      // Prepare the data according to the new API structure
      const apiData = {
        title: listingData.title,
        description: listingData.description,
        tagline: listingData.tagline,
        phone: listingData.phone,
        email: listingData.email,
        website: listingData.website,
        address: listingData.address,
        lat: listingData.lat,
        lng: listingData.lng,
        price_range: listingData.price_range,
        price_range_desc: listingData.price_range_desc,
        minimum_price: listingData.minimum_price,
        maximum_price: listingData.maximum_price,
        social_networks: listingData.socialNetworks || {},
        gallery: listingData.galleryImages || [],
        videos: listingData.videos || [],
        categories: listingData.selectedCategories || [],
        tags: listingData.selectedTags || [],
        post_type: listingData.post_type || 'listing',
        plan_id: listingData.plan_id || 1,
        cover_image: listingData.coverImage,
        cover_image_id: listingData.coverImageId,
        logo: listingData.logo,
        logo_id: listingData.logoId,
        business_hours: listingData.businessHours || {},
        custom_sections: listingData.customSections || {}
      };
      
      console.log('WordPress API: Creating listing with data:', {
        title: apiData.title,
        categories: apiData.categories,
        hasSocialNetworks: Object.keys(apiData.social_networks || {}).length > 0,
        hasGallery: (apiData.gallery || []).length,
        hasVideos: (apiData.videos || []).length,
        hasBusinessHours: Object.keys(apiData.business_hours || {}).length > 0
      });
      
      const response = await wordpressApi.post('/create/', apiData);
      console.log('WordPress API: Create listing response:', response.data);
      return response.data;
    } catch (error) {
      console.log('WordPress API: Failed to create listing:', error);
      console.log('WordPress API: Create listing error details:', {
        status: error.response?.status,
        statusText: error.response?.statusText,
        data: error.response?.data,
        headers: error.response?.headers
      });
      throw error;
    }
  },

  // Update listing
  updateListing: async (wpListingId, listingData) => {
    try {
      const response = await wordpressApi.put(`/update/${wpListingId}/`, listingData);
      return response.data;
    } catch (error) {
      console.log('Failed to update listing:', error);
      throw error;
    }
  },

  // Get listing details
  getListing: async (wpListingId) => {
    try {
      const session = await loadSession();
      if (!session?.token) {
        throw new Error('No authentication token available');
      }
      
      setWordPressAuthToken(session.token);
      
      const response = await wordpressApi.get(`/get/${wpListingId}/`);
      return response.data;
    } catch (error) {
      console.log('WordPress API: Failed to get listing:', error);
      throw error;
    }
  },

  // Create listing via external API (for non-authenticated users)
  createExternalListing: async (listingData, apiKey) => {
    try {
      const response = await wordpressApi.post('/external/create/', listingData, {
        headers: {
          'X-API-Key': apiKey
        }
      });
      return response.data;
    } catch (error) {
      console.log('WordPress API: Failed to create external listing:', error);
      throw error;
    }
  },

  // Sync all NoticeApp listings to WordPress
  syncAllListings: async () => {
    try {
      const response = await wordpressApi.post('/sync/');
      return response.data;
    } catch (error) {
      console.log('Failed to sync listings:', error);
      throw error;
    }
  },

  // Create category (admin function)
  createCategory: async (categoryData) => {
    try {
      const response = await wordpressApi.post('/categories/create/', categoryData);
      return response.data;
    } catch (error) {
      console.log('Failed to create category:', error);
      throw error;
    }
  },

  // Test connection
  testConnection: async () => {
    try {
      const response = await wordpressApi.get('/test-connection/');
      return response.data;
    } catch (error) {
      console.log('Failed to test connection:', error);
      throw error;
    }
  }
};

// Export the axios instance for direct use if needed
export { wordpressApi };

// Export default service
export default wordpressApiService;
