import React, { useState, useEffect } from 'react';
import { 
  View, 
  Text, 
  TextInput, 
  TouchableOpacity, 
  ScrollView, 
  Alert,
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  StyleSheet
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { wordpressApiService } from '../services/wordpressApi';
import { loadSession } from '../services/auth';

export default function CreatePersonalListingScreen({ navigation }) {
  const [loading, setLoading] = useState(false);
  const [categories, setCategories] = useState([]);
  const [selectedCategories, setSelectedCategories] = useState([]);
  
  // Form data
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    tagline: '',
    phone: '',
    email: '',
    website: '',
    address: '',
    lat: '',
    lng: '',
    price_range: '$$',
    price_range_desc: 'Moderate',
    minimum_price: '',
    maximum_price: '',
    post_type: 'listing',
    plan_id: 1
  });

  // Additional state for missing fields
  const [selectedTags, setSelectedTags] = useState([]);
  const [coverImage, setCoverImage] = useState(null);
  const [logo, setLogo] = useState(null);
  
  // Social media and business hours state
  const [socialNetworks, setSocialNetworks] = useState({
    facebook: '',
    twitter: '',
    instagram: '',
    linkedin: '',
    youtube: ''
  });
  
  const [businessHours, setBusinessHours] = useState({
    monday: { firstOpenHour: '', firstCloseHour: '', secondOpenHour: '', secondCloseHour: '' },
    tuesday: { firstOpenHour: '', firstCloseHour: '', secondOpenHour: '', secondCloseHour: '' },
    wednesday: { firstOpenHour: '', firstCloseHour: '', secondOpenHour: '', secondCloseHour: '' },
    thursday: { firstOpenHour: '', firstCloseHour: '', secondOpenHour: '', secondCloseHour: '' },
    friday: { firstOpenHour: '', firstCloseHour: '', secondOpenHour: '', secondCloseHour: '' },
    saturday: { firstOpenHour: '', firstCloseHour: '', secondOpenHour: '', secondCloseHour: '' },
    sunday: { firstOpenHour: '', firstCloseHour: '', secondOpenHour: '', secondCloseHour: '' }
  });
  
  const [galleryImages, setGalleryImages] = useState([]);
  const [videos, setVideos] = useState([]);

  useEffect(() => {
    loadCategories();
  }, []);

  const loadCategories = async () => {
    try {
      const response = await wordpressApiService.getCategories();
      
      if (response.success) {
        setCategories(response.data || []);
        console.log('Categories loaded successfully:', response.data?.length || 0);
      } else {
        console.log('Categories loading failed or empty:', response.message);
        setCategories([]);
        // Categories are optional, so we continue without them
      }
    } catch (error) {
      console.log('Failed to load categories:', error);
      setCategories([]);
      // Categories are optional, so we continue without them
    }
  };

  const handleInputChange = (field, value) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const toggleCategory = (categoryId) => {
    setSelectedCategories(prev => {
      if (prev.includes(categoryId)) {
        return prev.filter(id => id !== categoryId);
      } else {
        return [...prev, categoryId];
      }
    });
  };

  const handleSocialNetworkChange = (platform, value) => {
    setSocialNetworks(prev => ({
      ...prev,
      [platform]: value
    }));
  };

  const handleBusinessHoursChange = (day, field, value) => {
    setBusinessHours(prev => ({
      ...prev,
      [day]: {
        ...prev[day],
        [field]: value
      }
    }));
  };

  const addGalleryImage = (imageUrl) => {
    if (imageUrl.trim()) {
      setGalleryImages(prev => [...prev, {
        src: imageUrl.trim(),
        id: Date.now().toString(),
        fileName: `image_${Date.now()}.jpg`
      }]);
    }
  };

  const removeGalleryImage = (index) => {
    setGalleryImages(prev => prev.filter((_, i) => i !== index));
  };

  const addVideo = (videoUrl, name) => {
    if (videoUrl.trim()) {
      setVideos(prev => [...prev, {
        src: videoUrl.trim(),
        name: name.trim() || `Video ${prev.length + 1}`
      }]);
    }
  };

  const removeVideo = (index) => {
    setVideos(prev => prev.filter((_, i) => i !== index));
  };

  const validateForm = () => {
    if (!formData.title.trim()) {
      Alert.alert('Error', 'Please enter a title for your listing');
      return false;
    }
    if (!formData.description.trim()) {
      Alert.alert('Error', 'Please enter a description');
      return false;
    }
    if (!formData.phone.trim()) {
      Alert.alert('Error', 'Please enter a phone number');
      return false;
    }
    // Make categories optional if they're not available
    if (selectedCategories.length === 0 && categories.length > 0) {
      Alert.alert('Error', 'Please select at least one category');
      return false;
    }
    return true;
  };

  const handleSubmit = async () => {
    if (!validateForm()) return;

    setLoading(true);
    try {
      // Upload images if provided
      let coverImageData = null;
      let logoData = null;
      let galleryData = [];

      try {
        // Upload cover image
        if (coverImage) {
          console.log('Uploading cover image:', coverImage);
          coverImageData = await wordpressApiService.uploadImage(coverImage, 'cover_image');
          console.log('Cover image uploaded:', coverImageData);
        }

        // Upload logo
        if (logo) {
          console.log('Uploading logo:', logo);
          logoData = await wordpressApiService.uploadImage(logo, 'logo');
          console.log('Logo uploaded:', logoData);
        }

        // Upload gallery images
        if (galleryImages && galleryImages.length > 0) {
          console.log('Uploading gallery images:', galleryImages.length);
          for (const image of galleryImages) {
            try {
              const galleryImageData = await wordpressApiService.uploadImage(image.src, 'gallery');
              galleryData.push({
                src: galleryImageData.image_url,
                id: galleryImageData.attachment_id,
                fileName: galleryImageData.filename
              });
              console.log('Gallery image uploaded:', galleryImageData);
            } catch (error) {
              console.log('Failed to upload gallery image:', error);
              // Continue with other images
            }
          }
        }
      } catch (error) {
        console.log('Image upload error:', error);
        Alert.alert(
          'Image Upload Error',
          'Some images failed to upload, but the listing will still be created.',
          [{ text: 'Continue' }]
        );
      }
      
      // Prepare listing data with uploaded image information
      const listingData = {
        ...formData,
        selectedCategories,
        selectedTags,
        socialNetworks,
        businessHours,
        videos,
        // Use uploaded image data
        coverImage: coverImageData?.image_url || coverImage,
        coverImageId: coverImageData?.attachment_id,
        logo: logoData?.image_url || logo,
        logoId: logoData?.attachment_id,
        galleryImages: galleryData.length > 0 ? galleryData : galleryImages,
        displayName: 'Anonymous User' // Default display name for public submissions
      };

      const response = await wordpressApiService.createListing(listingData);
      
      if (response.success) {
        Alert.alert(
          'Success!', 
          'Your listing has been created successfully',
          [
            {
              text: 'OK',
              onPress: () => navigation.goBack()
            }
          ]
        );
      } else {
        Alert.alert('Error', response.message || 'Failed to create listing');
      }
    } catch (error) {
      console.log('Create listing error:', error);
      Alert.alert('Error', 'Failed to create listing. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView 
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
    >
      {/* Header */}
      <View style={styles.header}>
        <View style={styles.headerContent}>
          <TouchableOpacity onPress={() => navigation.goBack()} style={styles.headerButton}>
            <Ionicons name="close" size={24} color="#6b7280" />
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Create Personal Listing</Text>
          <TouchableOpacity 
            onPress={handleSubmit} 
            disabled={loading}
            style={[styles.headerButton, loading && styles.disabledButton]}
          >
            {loading ? (
              <ActivityIndicator size="small" color="#0b0c10" />
            ) : (
              <Text style={styles.postButton}>Post</Text>
            )}
          </TouchableOpacity>
        </View>
      </View>

      <ScrollView style={styles.scrollView} contentContainerStyle={styles.scrollContent}>
        {/* Title */}
        <View style={styles.inputGroup}>
          <Text style={styles.label}>
            Title <Text style={styles.required}>*</Text>
          </Text>
          <TextInput
            style={styles.textInput}
            placeholder="Enter listing title"
            value={formData.title}
            onChangeText={(value) => handleInputChange('title', value)}
            maxLength={100}
          />
        </View>

        {/* Tagline */}
        <View style={styles.inputGroup}>
          <Text style={styles.label}>Tagline</Text>
          <TextInput
            style={styles.textInput}
            placeholder="Short description (optional)"
            value={formData.tagline}
            onChangeText={(value) => handleInputChange('tagline', value)}
            maxLength={200}
          />
        </View>

        {/* Description */}
        <View style={styles.inputGroup}>
          <Text style={styles.label}>
            Description <Text style={styles.required}>*</Text>
          </Text>
          <TextInput
            style={[styles.textInput, styles.textArea]}
            placeholder="Describe your business or service"
            value={formData.description}
            onChangeText={(value) => handleInputChange('description', value)}
            multiline
            maxLength={1000}
          />
        </View>

        {/* Contact Information */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Contact Information</Text>
          
          {/* Phone */}
          <View style={styles.inputGroup}>
            <Text style={styles.label}>
              Phone <Text style={styles.required}>*</Text>
            </Text>
            <TextInput
              style={styles.textInput}
              placeholder="+263 77 123 4567"
              value={formData.phone}
              onChangeText={(value) => handleInputChange('phone', value)}
              keyboardType="phone-pad"
            />
          </View>

          {/* Email */}
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Email</Text>
            <TextInput
              style={styles.textInput}
              placeholder="contact@business.co.zw"
              value={formData.email}
              onChangeText={(value) => handleInputChange('email', value)}
              keyboardType="email-address"
              autoCapitalize="none"
            />
          </View>

          {/* Website */}
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Website</Text>
            <TextInput
              style={styles.textInput}
              placeholder="https://business.co.zw"
              value={formData.website}
              onChangeText={(value) => handleInputChange('website', value)}
              keyboardType="url"
              autoCapitalize="none"
            />
          </View>

          {/* Address */}
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Address</Text>
            <TextInput
              style={styles.textInput}
              placeholder="123 Main Street, Harare, Zimbabwe"
              value={formData.address}
              onChangeText={(value) => handleInputChange('address', value)}
            />
          </View>

          {/* Location Coordinates */}
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Location Coordinates (Optional)</Text>
            <View style={styles.coordinatesContainer}>
              <View style={styles.coordinateInput}>
                <Text style={styles.coordinateLabel}>Latitude</Text>
                <TextInput
                  style={styles.textInput}
                  placeholder="-17.8292"
                  value={formData.lat}
                  onChangeText={(value) => handleInputChange('lat', value)}
                  keyboardType="numeric"
                />
              </View>
              <View style={styles.coordinateInput}>
                <Text style={styles.coordinateLabel}>Longitude</Text>
                <TextInput
                  style={styles.textInput}
                  placeholder="31.0522"
                  value={formData.lng}
                  onChangeText={(value) => handleInputChange('lng', value)}
                  keyboardType="numeric"
                />
              </View>
            </View>
          </View>

          {/* Pricing Information */}
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Pricing Information</Text>
            <View style={styles.pricingContainer}>
              <View style={styles.priceInput}>
                <Text style={styles.priceLabel}>Minimum Price</Text>
                <TextInput
                  style={styles.textInput}
                  placeholder="10"
                  value={formData.minimum_price}
                  onChangeText={(value) => handleInputChange('minimum_price', value)}
                  keyboardType="numeric"
                />
              </View>
              <View style={styles.priceInput}>
                <Text style={styles.priceLabel}>Maximum Price</Text>
                <TextInput
                  style={styles.textInput}
                  placeholder="100"
                  value={formData.maximum_price}
                  onChangeText={(value) => handleInputChange('maximum_price', value)}
                  keyboardType="numeric"
                />
              </View>
            </View>
          </View>
        </View>

        {/* Categories */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>
            Categories {categories.length > 0 && <Text style={styles.required}>*</Text>}
          </Text>
          <View style={styles.categoriesContainer}>
            {categories.map((category) => (
              <TouchableOpacity
                key={category.id}
                onPress={() => toggleCategory(category.id)}
                style={[
                  styles.categoryButton,
                  selectedCategories.includes(category.id) && styles.categoryButtonSelected
                ]}
              >
                <Text style={[
                  styles.categoryText,
                  selectedCategories.includes(category.id) && styles.categoryTextSelected
                ]}>
                  {category.name}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
          {categories.length === 0 && (
            <View style={styles.emptyStateContainer}>
              <Text style={styles.emptyText}>Categories not available</Text>
              <Text style={styles.emptySubtext}>
                You can still create your listing without categories
              </Text>
            </View>
          )}
        </View>

        {/* Tags */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Tags (Optional)</Text>
          <TextInput
            style={styles.textInput}
            placeholder="Enter tags separated by commas (e.g., restaurant, food, delivery)"
            value={selectedTags.join(', ')}
            onChangeText={(value) => {
              const tags = value.split(',').map(tag => tag.trim()).filter(tag => tag.length > 0);
              setSelectedTags(tags);
            }}
          />
          <Text style={styles.helpText}>
            Tags help people find your listing. Separate multiple tags with commas.
          </Text>
        </View>

        {/* Social Media */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Social Media Links (Optional)</Text>
          <View style={styles.socialContainer}>
            <View style={styles.socialInput}>
              <Text style={styles.socialLabel}>Facebook</Text>
              <TextInput
                style={styles.textInput}
                placeholder="https://facebook.com/yourpage"
                value={socialNetworks.facebook}
                onChangeText={(value) => handleSocialNetworkChange('facebook', value)}
                keyboardType="url"
                autoCapitalize="none"
              />
            </View>
            <View style={styles.socialInput}>
              <Text style={styles.socialLabel}>Instagram</Text>
              <TextInput
                style={styles.textInput}
                placeholder="https://instagram.com/yourpage"
                value={socialNetworks.instagram}
                onChangeText={(value) => handleSocialNetworkChange('instagram', value)}
                keyboardType="url"
                autoCapitalize="none"
              />
            </View>
            <View style={styles.socialInput}>
              <Text style={styles.socialLabel}>Twitter</Text>
              <TextInput
                style={styles.textInput}
                placeholder="https://twitter.com/yourpage"
                value={socialNetworks.twitter}
                onChangeText={(value) => handleSocialNetworkChange('twitter', value)}
                keyboardType="url"
                autoCapitalize="none"
              />
            </View>
            <View style={styles.socialInput}>
              <Text style={styles.socialLabel}>LinkedIn</Text>
              <TextInput
                style={styles.textInput}
                placeholder="https://linkedin.com/company/yourcompany"
                value={socialNetworks.linkedin}
                onChangeText={(value) => handleSocialNetworkChange('linkedin', value)}
                keyboardType="url"
                autoCapitalize="none"
              />
            </View>
            <View style={styles.socialInput}>
              <Text style={styles.socialLabel}>YouTube</Text>
              <TextInput
                style={styles.textInput}
                placeholder="https://youtube.com/channel/yourchannel"
                value={socialNetworks.youtube}
                onChangeText={(value) => handleSocialNetworkChange('youtube', value)}
                keyboardType="url"
                autoCapitalize="none"
              />
            </View>
          </View>
        </View>

        {/* Business Hours */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Business Hours (Optional)</Text>
          <Text style={styles.helpText}>
            Leave empty for closed days. Use 24-hour format (e.g., 09:00, 17:00)
          </Text>
          {Object.keys(businessHours).map((day) => (
            <View key={day} style={styles.dayContainer}>
              <Text style={styles.dayLabel}>{day.charAt(0).toUpperCase() + day.slice(1)}</Text>
              <View style={styles.hoursContainer}>
                <View style={styles.hourInput}>
                  <Text style={styles.hourLabel}>Open</Text>
                  <TextInput
                    style={styles.hourTextInput}
                    placeholder="09:00"
                    value={businessHours[day].firstOpenHour}
                    onChangeText={(value) => handleBusinessHoursChange(day, 'firstOpenHour', value)}
                  />
                </View>
                <View style={styles.hourInput}>
                  <Text style={styles.hourLabel}>Close</Text>
                  <TextInput
                    style={styles.hourTextInput}
                    placeholder="17:00"
                    value={businessHours[day].firstCloseHour}
                    onChangeText={(value) => handleBusinessHoursChange(day, 'firstCloseHour', value)}
                  />
                </View>
              </View>
            </View>
          ))}
        </View>

        {/* Gallery Images */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Gallery Images (Optional)</Text>
          <Text style={styles.helpText}>
            Add image URLs to showcase your business. Images will be displayed in your listing.
          </Text>
          {galleryImages.map((image, index) => (
            <View key={index} style={styles.galleryItem}>
              <Text style={styles.galleryUrl}>{image.src}</Text>
              <TouchableOpacity
                onPress={() => removeGalleryImage(index)}
                style={styles.removeButton}
              >
                <Ionicons name="close-circle" size={20} color="#ef4444" />
              </TouchableOpacity>
            </View>
          ))}
          <View style={styles.addItemContainer}>
            <TextInput
              style={[styles.textInput, styles.addItemInput]}
              placeholder="Enter image URL (e.g., https://example.com/image.jpg)"
              onSubmitEditing={(e) => {
                addGalleryImage(e.nativeEvent.text);
                e.target.clear();
              }}
            />
            <TouchableOpacity
              onPress={() => {
                // This would trigger the input above
              }}
              style={styles.addButton}
            >
              <Ionicons name="add-circle" size={24} color="#0b0c10" />
            </TouchableOpacity>
          </View>
        </View>

        {/* Videos */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Videos (Optional)</Text>
          <Text style={styles.helpText}>
            Add video URLs (YouTube, Vimeo, etc.) to showcase your business.
          </Text>
          {videos.map((video, index) => (
            <View key={index} style={styles.videoItem}>
              <View style={styles.videoInfo}>
                <Text style={styles.videoName}>{video.name}</Text>
                <Text style={styles.videoUrl}>{video.src}</Text>
              </View>
              <TouchableOpacity
                onPress={() => removeVideo(index)}
                style={styles.removeButton}
              >
                <Ionicons name="close-circle" size={20} color="#ef4444" />
              </TouchableOpacity>
            </View>
          ))}
          <View style={styles.addItemContainer}>
            <TextInput
              style={[styles.textInput, styles.addItemInput]}
              placeholder="Enter video URL (e.g., https://youtube.com/watch?v=abc123)"
              onSubmitEditing={(e) => {
                addVideo(e.nativeEvent.text, '');
                e.target.clear();
              }}
            />
            <TouchableOpacity
              onPress={() => {
                // This would trigger the input above
              }}
              style={styles.addButton}
            >
              <Ionicons name="add-circle" size={24} color="#0b0c10" />
            </TouchableOpacity>
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  header: {
    paddingTop: 48,
    paddingHorizontal: 16,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#eee',
    backgroundColor: '#fff',
  },
  headerContent: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  headerButton: {
    paddingVertical: 8,
    paddingHorizontal: 8,
  },
  disabledButton: {
    opacity: 0.5,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: '#0b0c10',
  },
  postButton: {
    color: '#0b0c10',
    fontWeight: '700',
    fontSize: 16,
  },
  scrollView: {
    flex: 1,
  },
  scrollContent: {
    padding: 16,
    paddingBottom: 32,
  },
  inputGroup: {
    marginBottom: 16,
  },
  label: {
    fontSize: 16,
    fontWeight: '600',
    color: '#0b0c10',
    marginBottom: 8,
  },
  required: {
    color: '#ef4444',
  },
  textInput: {
    borderWidth: 1,
    borderColor: '#e5e7eb',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    backgroundColor: '#ffffff',
  },
  textArea: {
    height: 100,
    textAlignVertical: 'top',
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: '#0b0c10',
    marginBottom: 12,
  },
  categoriesContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  categoryButton: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    borderWidth: 1,
    borderColor: '#e5e7eb',
    backgroundColor: '#ffffff',
  },
  categoryButtonSelected: {
    borderColor: '#0b0c10',
    backgroundColor: '#0b0c10',
  },
  categoryText: {
    color: '#0b0c10',
    fontWeight: '600',
  },
  categoryTextSelected: {
    color: '#ffffff',
  },
  emptyText: {
    color: '#6b7280',
    fontStyle: 'italic',
    textAlign: 'center',
    marginTop: 16,
  },
  emptyStateContainer: {
    alignItems: 'center',
    marginTop: 16,
    padding: 16,
    backgroundColor: '#f9fafb',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#e5e7eb',
  },
  emptySubtext: {
    color: '#9ca3af',
    fontSize: 14,
    textAlign: 'center',
    marginTop: 4,
  },
  coordinatesContainer: {
    flexDirection: 'row',
    gap: 12,
  },
  coordinateInput: {
    flex: 1,
  },
  coordinateLabel: {
    fontSize: 14,
    fontWeight: '500',
    color: '#6b7280',
    marginBottom: 4,
  },
  pricingContainer: {
    flexDirection: 'row',
    gap: 12,
  },
  priceInput: {
    flex: 1,
  },
  priceLabel: {
    fontSize: 14,
    fontWeight: '500',
    color: '#6b7280',
    marginBottom: 4,
  },
  helpText: {
    fontSize: 12,
    color: '#6b7280',
    marginTop: 4,
    fontStyle: 'italic',
  },
  socialContainer: {
    gap: 12,
  },
  socialInput: {
    marginBottom: 12,
  },
  socialLabel: {
    fontSize: 14,
    fontWeight: '500',
    color: '#6b7280',
    marginBottom: 4,
  },
  dayContainer: {
    marginBottom: 16,
    padding: 12,
    backgroundColor: '#f9fafb',
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#e5e7eb',
  },
  dayLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: '#0b0c10',
    marginBottom: 8,
  },
  hoursContainer: {
    flexDirection: 'row',
    gap: 12,
  },
  hourInput: {
    flex: 1,
  },
  hourLabel: {
    fontSize: 12,
    fontWeight: '500',
    color: '#6b7280',
    marginBottom: 4,
  },
  hourTextInput: {
    borderWidth: 1,
    borderColor: '#e5e7eb',
    borderRadius: 6,
    padding: 8,
    fontSize: 14,
    backgroundColor: '#ffffff',
  },
  galleryItem: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 12,
    backgroundColor: '#f9fafb',
    borderRadius: 8,
    marginBottom: 8,
    borderWidth: 1,
    borderColor: '#e5e7eb',
  },
  galleryUrl: {
    flex: 1,
    fontSize: 14,
    color: '#0b0c10',
  },
  videoItem: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 12,
    backgroundColor: '#f9fafb',
    borderRadius: 8,
    marginBottom: 8,
    borderWidth: 1,
    borderColor: '#e5e7eb',
  },
  videoInfo: {
    flex: 1,
  },
  videoName: {
    fontSize: 14,
    fontWeight: '500',
    color: '#0b0c10',
    marginBottom: 2,
  },
  videoUrl: {
    fontSize: 12,
    color: '#6b7280',
  },
  removeButton: {
    padding: 4,
  },
  addItemContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  addItemInput: {
    flex: 1,
  },
  addButton: {
    padding: 8,
  },
});
